import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class RecoveryBundle(unittest.TestCase):
    def test_pipeline_recovery(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-7d29308.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "99201bbc1ccf8b8cb57f45c40255cd6f84ae3b456d63aafe586afdcbd3436f2c")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable, "-I", "axi.pyz", *args], cwd=tmp, timeout=30))
            def submit(spec):
                return cli("task", "submit", "--spec", spec)["run_id"]
            src = submit("fixtures/cart.json")
            cli("run", src, "--program", "fixtures/cart-expression.json")
            draft = cli("experience", "extract", src)
            node, version = draft["node"], str(draft["version"])
            cli("experience", "verify", node, version, "--checks", "fixtures/cart-validation.json")
            cli("experience", "promote", node, version, "--reason", "synthetic-cart")
            root = Path(tmp)
            task = json.loads((root / "fixtures/cart.json").read_bytes())
            task["family"] = "backend.pipeline"
            task["objective"] = task["requirements"][0]["text"] = "Apply net credit to goods"
            task["evaluator_version"] = task["requirements"][0]["acceptance_ref"] = "pipeline.v1"
            task["case"] = dict(inputs=dict(amounts=[10,20], credits=[5,4], discount=1), steps={
                "credit": dict(node=node, args=dict(prices="input.credits", discount="input.discount")),
                "finish": dict(node=node, args=dict(prices="input.amounts", discount="step.credit"))})
            (root/"draft.json").write_text(json.dumps(task), encoding="utf8")
            path = cli("prepare-pipeline", "draft.json")["file"]
            run = submit(path)
            stop = """
import os
import sys
sys.path.insert(0, 'axi.pyz')
from axi import graph
from axi.__main__ import automatic
save = graph._save_stage
def interrupt(*args):
    save(*args)
    os._exit(63)
graph._save_stage = interrupt
automatic(sys.argv[1])
"""
            child = subprocess.run([sys.executable, "-I", "-c", stop, run], cwd=tmp, timeout=30)
            self.assertEqual(child.returncode, 63)
            self.assertEqual(cli("report", "--run", run)["events"][-1]["state"], "RUNNING")
            authority = cli("authority")["authority"]
            target = tempfile.TemporaryDirectory()
            self.addCleanup(target.cleanup)
            dest = Path(target.name)
            shutil.copytree(root / ".axi", dest / ".axi")
            shutil.copy2(root / "axi.pyz", dest / "axi.pyz")
            tmp = target.name
            root = dest
            for command, reason in ((["run", run, "--resume-pipeline"], "workspace_moved"),
                                    (["restore", "--authority", "0"*64, "--approve"], "authority_mismatch")):
                blocked = subprocess.run([sys.executable, "-I", "axi.pyz", *command],
                                         cwd=tmp, timeout=30, capture_output=True)
                self.assertEqual(blocked.returncode, 3, blocked.stderr)
                self.assertEqual(json.loads(blocked.stdout)["reason"], reason)
            restored = cli("restore", "--authority", authority, "--approve")
            self.assertNotEqual(restored["authority"], authority)
            self.assertEqual(restored["status"], "BOUND")
            events = cli("run", run, "--resume-pipeline")["events"]
            self.assertEqual(events[-1]["state"], "COMPLETED")
            self.assertEqual([s["restored"] for s in events[-2]["detail"]["steps"]], [True, False])
            obj = root / ".axi/objects" / events[-1]["detail"]["artifact"]
            self.assertEqual(json.loads(obj.read_bytes()), {"value": 22})
            other = cli("run", submit(path), "--auto")["events"]
            self.assertTrue(all(s["reused_run"] == run for s in other[-2]["detail"]["steps"]))
            self.assertFalse(any(s["restored"] for s in other[-2]["detail"]["steps"]))
            print("PIPELINE_ZIP_RECOVERY", json.dumps(dict(exit=child.returncode, result=22, moved=restored["status"],
                  restored=[s["name"] for s in events[-2]["detail"]["steps"] if s["restored"]])), flush=True)

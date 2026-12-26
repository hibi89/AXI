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


class WorkflowBundle(unittest.TestCase):
    def test_workflow_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-0893795.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "95c78cdc0c7a8c9cd102b475c4913d11f32fba975fc806ff42dedc37846d0556")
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
            root = Path(tmp)
            parent = submit("fixtures/workflow.events.json")
            cli("run", parent, "--auto")

            def event(state):
                return dict(order="B", id="B-" + state, state=state)
            def save(name, *events):
                (root / name).write_text(json.dumps({"events": events}), encoding="utf8")
            save("open.json", event("open"), event("open"))
            save("other.json", dict(order="C", id="C-open", state="open"))
            save("rest.json", event("open"), event("approved"), event("done"))
            first = cli("append-workflow", parent, "open.json")
            self.assertEqual([first["status"], first["added"], first["duplicates"]], ["QUEUED", 1, 1])
            again = cli("append-workflow", parent, "open.json")
            self.assertEqual(again, dict(status="EXISTING", run_id=first["run_id"]))
            conflict = subprocess.run([sys.executable, "-I", "axi.pyz", "append-workflow", parent, "other.json"],
                                      cwd=tmp, timeout=30, capture_output=True)
            self.assertEqual(conflict.returncode, 3)
            self.assertEqual(json.loads(conflict.stdout), dict(status="CONFLICT", run_id=first["run_id"]))
            snapshot = cli("snapshot", "create")
            target = tempfile.TemporaryDirectory()
            self.addCleanup(target.cleanup)
            dest = Path(target.name)
            shutil.copytree(root / snapshot["folder"], dest / "backup")
            for name in ("axi.pyz", "open.json", "rest.json"):
                shutil.copy2(root / name, dest / name)
            tmp = target.name
            restored = cli("snapshot", "restore", "backup", "--evidence", snapshot["evidence"],
                           "--authority", snapshot["authority"], "--approve")
            self.assertEqual(restored["status"], "BOUND")
            self.assertEqual(cli("append-workflow", parent, "open.json"), again)
            run = first["run_id"]
            self.assertEqual(cli("run", run, "--auto")["events"][-1]["state"], "COMPLETED")
            self.assertEqual(cli("append-workflow", run, "open.json")["status"], "UNCHANGED")
            follow = cli("append-workflow", run, "rest.json")
            final = cli("run", follow["run_id"], "--auto")["events"][-1]
            self.assertEqual(final["state"], "COMPLETED")
            result = json.loads((dest / ".axi/objects" / final["detail"]["artifact"]).read_bytes())
            self.assertEqual(result, dict(states={"A": "done", "B": "done"}, applied=6, duplicates=3))
            self.assertEqual(cli("audit")["status"], "CLEAN")
            print("WORKFLOW_ZIP", json.dumps(dict(result=result, replay=again["status"],
                  conflict=conflict.returncode, restore=restored["status"], audit="CLEAN")), flush=True)

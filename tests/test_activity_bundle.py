import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class ActivityBundle(unittest.TestCase):
    def test_activity_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-d3faab2.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "6d74ab8188a05e3a27d91becb2ca04ed7d8d51d7287ff99d65c384ce024ac7e4")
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
            first = submit("fixtures/settlement.json")
            last = cli("run", first, "--auto")["events"][-1]
            second = submit("fixtures/research.evidence.json")
            def hold(run):
                result = subprocess.run([sys.executable, "-I", "axi.pyz", "run", run, "--auto"],
                                        cwd=tmp, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 3, result.stderr)
                self.assertEqual(json.loads(result.stdout)["events"][-1]["state"], "HOLD")
            hold(second)
            third = submit("fixtures/cart.json")
            hold(third)
            fourth = submit("fixtures/workflow.events.json")
            view = cli("activity", "--limit", "2")
            self.assertEqual([i["state"] for i in view["items"]], ["QUEUED", "HOLD"])
            self.assertIsNone(view["items"][0]["model_calls"])
            self.assertEqual(view["items"][1]["reason"], "no_approved_expression_or_model")
            cli("run", fourth, "--auto")
            older = cli("activity", "--limit", "2", "--snapshot", str(view["snapshot"]),
                        "--before", str(view["next_before"]))
            self.assertEqual([i["run_id"] for i in older["items"]], [second, first])
            self.assertEqual(older["items"][0]["reason"], "disputed")
            before = cli("activity")
            self.assertEqual(before["status"], "OK")
            self.assertEqual(len(before["groups"]), 4)
            artifact = Path(tmp) / ".axi/objects" / last["detail"]["artifact"]
            artifact.write_bytes(b"{}")
            event = subprocess.run([sys.executable, "-I", "axi.pyz", "activity"], cwd=tmp,
                                   capture_output=True, timeout=30)
            self.assertEqual(event.returncode, 3)
            after = json.loads(event.stdout)
            self.assertEqual(after["status"], "CHECK")
            self.assertEqual(after["items"][-1]["state"], "UNVERIFIED")
            self.assertEqual(after["items"][:-1], before["items"][:-1])
            self.assertNotIn(b"example.test", event.stdout)
            print("ACTIVITY_ZIP", json.dumps(dict(families=len(before["groups"]),
                  states=[r["state"] for r in before["items"]],
                  after=[r["state"] for r in after["items"]], exit=event.returncode)), flush=True)

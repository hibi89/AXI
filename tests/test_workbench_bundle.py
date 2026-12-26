import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class WorkbenchBundle(unittest.TestCase):
    def test_transform_and_controls(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-40b3507.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "4e1ae525c9557bdbac7f40260f4576a1f05fbfe01740c043cc80966e88885177")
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
            run = submit("fixtures/cart.json")
            self.assertEqual(cli("control", "pause", run)["state"], "PAUSED")
            self.assertEqual(cli("control", "resume", run)["state"], "QUEUED")
            cli("run", run, "--program", "fixtures/cart-expression.json")
            node = cli("experience", "extract", run)["node"]
            self.assertEqual(cli("experience", "verify", node, "1", "--checks",
                                 "fixtures/cart-validation.json")["state"], "validated")
            cli("experience", "promote", node, "1", "--reason", "package-test")
            path = cli("node", "export", node)["file"]
            task = json.loads((Path(tmp) / "fixtures/cart.json").read_bytes())
            task["case"] = {"prices": [15, 23, 65], "discount": 20}
            (Path(tmp) / "new.json").write_text(json.dumps(task), encoding="utf8")
            events = cli("node", "run", path, submit("new.json"))["events"]
            self.assertEqual(events[-2]["detail"]["model_calls"], 0)
            artifact = Path(tmp) / ".axi/objects" / events[-1]["detail"]["artifact"]
            self.assertEqual(json.loads(artifact.read_bytes()), {"value": 83})
            self.assertEqual(cli("audit")["status"], "CLEAN")

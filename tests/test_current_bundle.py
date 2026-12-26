import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class CurrentBundle(unittest.TestCase):
    def test_current_checkpoint_copy(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-494f34e.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "9c856857bf7059bf1b4c69b165010568d5fe013552d26e155979c6ba0eccbaaa")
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
            spec = "fixtures/settlement.json"
            source = submit(spec)
            expected = cli("run", source)["events"][-1]["detail"]["artifact"]
            name = cli("experience", "extract", source, "--strategy", "compact.v2")["node"]
            cli("experience", "verify", name, "1")
            cli("experience", "promote", name, "1", "--reason", "zip")
            path = cli("node", "export", name)["file"]
            first = submit(spec)
            cli("node", "run", path, first)
            result = cli("node", "run", path, submit(spec))["events"]
            self.assertEqual(result[-1]["detail"]["artifact"], expected)
            steps = result[-2]["detail"]["steps"]
            self.assertEqual(len(steps), 3)
            self.assertTrue(all(s["atomic_copy"] and s["reused_run"] == first for s in steps))
            self.assertEqual(cli("audit")["status"], "CLEAN")

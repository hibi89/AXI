import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class LockedBundle(unittest.TestCase):
    def test_offline(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-a3e344e.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "70bdb2763048da9f52ff36e12ba2d3c7cba1611ac83ee12d98bb8f61c9227cdf")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable, "-I", "axi.pyz", *args], cwd=tmp, timeout=30))
            def submit():
                return cli("task", "submit", "--spec", "fixtures/settlement.json",
                           "--asset", "rates", "1")["run_id"]
            cli("asset", "register", "fixtures/adjustments.json")
            run = submit()
            cli("run", run)
            node = cli("experience", "extract", run, "--strategy", "compact.v2")["node"]
            cli("experience", "verify", node, "1")
            cli("experience", "promote", node, "1", "--reason", "synthetic")
            file = cli("node", "export", node)["file"]
            result = cli("node", "run", file, submit())["events"]
            self.assertEqual(len(result[-2]["detail"]["steps"]), 3)
            output = Path(tmp) / ".axi/objects" / result[-1]["detail"]["artifact"]
            self.assertEqual(json.loads(output.read_bytes())["total_cents"], 160)
            self.assertEqual(cli("audit")["status"], "CLEAN")

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class CostBundle(unittest.TestCase):
    def test_archived_cost_details(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-d63cde5.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "e553f77d641760cb15a12db759b5e418f2a389cdbd1a58b566c6c7c15bdf5e45")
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
            run = submit(spec)
            cli("run", run)
            node = cli("experience", "extract", run)["node"]
            cli("experience", "verify", node, "1")
            cli("experience", "promote", node, "1", "--reason", "package-test")
            cli("run", submit(spec))
            details = cli("experience", "details", node, "1")
            self.assertEqual(details["costs"]["uses"], 1)
            self.assertGreater(details["costs"]["source"]["solve_ns"], 0)
            self.assertEqual(details["costs"]["use_totals"]["calls"], 0)
            self.assertEqual(cli("audit")["status"], "CLEAN")

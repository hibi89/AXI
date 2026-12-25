import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class BackendBundle(unittest.TestCase):
    def test_offline(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-613f82d.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "f6acaa7d39c8ca501fe7c17f2b7e0bab32e87f2713541baaa9ace127aa5119fe")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable, "-I", "axi.pyz", *args], cwd=tmp, timeout=30))
            summary = cli("bench", "run", "--suite", "backend40", "--arm", "B0",
                          "--mode", "deterministic")
            self.assertEqual(summary["passed_probes"], 285)
            self.assertEqual(summary["counts"]["PASS"], 120)
            self.assertEqual(summary["model_calls"], 0)
            folder = Path(tmp) / ".axi" / "runs" / summary["run_id"]
            self.assertEqual(len((folder / "results.jsonl").read_text().splitlines()), 120)

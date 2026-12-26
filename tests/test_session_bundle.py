import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class SessionBundle(unittest.TestCase):
    def test_incomplete_compare(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-43c37f8.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "0533b27dc7e3ac20134c6aec2bc80c40b87a17c76e8c23bfaceac02bcda00f7e")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            proc = subprocess.run([sys.executable, "-I", "axi.pyz", "bench", "compare",
                                   "--suite", "backend40", "--mode", "model", "--model",
                                   "axi-absent-test:never-installed"], cwd=tmp, timeout=25, capture_output=True)
            self.assertEqual(proc.returncode, 3)
            summary = json.loads(proc.stdout)
            self.assertFalse(summary["model_identity_verified"])
            self.assertIsNone(summary["model_calls"])
            self.assertEqual(summary["counts"], {"PASS": 0, "FAILED": 0, "NOT_RUN": 720})
            folder = Path(tmp) / ".axi/runs" / summary["run_id"]
            rows = [json.loads(line) for line in (folder / "results.jsonl").read_bytes().splitlines()]
            self.assertEqual(len({(r["id"], r["arm"], r["rep"]) for r in rows}), 720)
            self.assertTrue(all(r["usage"] is None for r in rows))
            print("SESSION_HOLD", summary["hold"], summary["counts"])

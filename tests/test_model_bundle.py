import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class ModelBundle(unittest.TestCase):
    def test_model_probe(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-deb8a0c.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "e63d11cdbe5db00f3400f0ff7e8417bf3b024624cbb32db9e74fffabbe942f1d")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            def probe(name):
                proc = subprocess.run([sys.executable, "-I", "axi.pyz", "doctor", "--model", name],
                                      cwd=tmp, timeout=15, capture_output=True)
                self.assertEqual(proc.returncode, 3)
                data = json.loads(proc.stdout)
                self.assertEqual(data["model"], "NOT_RUN")
                return data["hold"]
            self.assertEqual(probe("probe:cloud"), "local_id_required")
            reason = probe("axi-absent-test:never-installed")
            print("MODEL_PROBE", reason)
            self.assertIn(reason, ("unavailable", "local_model_missing_or_ambiguous", "timeout"))

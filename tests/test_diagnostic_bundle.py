import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class DiagnosticBundle(unittest.TestCase):
    def test_offline_diagnose_export(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-4889ac6.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "a00f054fb35b770f5b715ba4ef46880f6b54caa60741a6043d1c6d34cff8f5ec")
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
            result = cli("diagnose")
            self.assertEqual(result["status"], "FINISHED")
            self.assertEqual(cli("diagnose", "--resume", result["run_id"])["samples"], 1)
            spec = "fixtures/settlement.json"
            run = submit(spec)
            cli("run", run)
            exported = cli("export", "--run", run, "--redacted")
            self.assertFalse(exported["result_included"])
            report = cli("inspect-export", exported["file"], "--spec", spec)
            self.assertEqual(report["status"], "REFERENCES_MATCH")
            self.assertEqual(report["trust"], "UNASSESSED")
            self.assertEqual(cli("audit")["status"], "CLEAN")

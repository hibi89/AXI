import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from axi.diagnostic import diagnose


class Diagnostic(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)

    def test_isolated_cli(self):
        Path(".axi").mkdir()
        db = Path(".axi/store.sqlite")
        db.write_bytes(b"unrelated")
        out = subprocess.check_output([sys.executable, "-I", "-m", "axi", "diagnose"])
        result = json.loads(out)
        print("DIAGNOSTIC", result)
        folder = Path(result["directory"])
        row = json.loads((folder / "sample-00000.json").read_bytes())
        print("SAMPLE", row)
        self.assertEqual(result["status"], "FINISHED")
        self.assertEqual(row["expected_total"], 150)
        self.assertEqual(row["restored_steps"], 3)
        self.assertTrue(row["ledger_reopen"])
        if sys.platform in ("win32", "linux"):
            self.assertGreater(row["process_peak_bytes"], 0)
        self.assertEqual(diagnose(resume=result["run_id"])["samples"], 1)
        self.assertEqual(db.read_bytes(), b"unrelated")

    def test_resume(self):
        with patch("axi.diagnostic.time.sleep", side_effect=KeyboardInterrupt()):
            result = diagnose(2)
        self.assertEqual(result["status"], "INTERRUPTED")
        resumed = diagnose(resume=result["run_id"])
        self.assertEqual(resumed["samples"], 2)
        self.assertEqual(resumed["status"], "FINISHED")

    def test_hold_and_failure(self):
        with patch("axi.diagnostic.shutil.disk_usage", return_value=SimpleNamespace(free=0)):
            result = diagnose()
        self.assertEqual(result["status"], "DISK_HOLD")
        with patch("axi.diagnostic.sample", side_effect=ValueError()):
            failed = diagnose(resume=result["run_id"])
        self.assertEqual(failed["status"], "FAILED")
        self.assertEqual(diagnose(resume=result["run_id"])["failures"], 1)
        with self.assertRaises(ValueError):
            diagnose(resume="../escape")
        with self.assertRaises(ValueError):
            diagnose(28801)

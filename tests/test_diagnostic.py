import json
import os
import subprocess
import sys
import tempfile
import time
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
        # Control only the scheduler clock. Real samples still run, even on a slow runner.
        with patch("axi.diagnostic.time", wraps=time) as clock:
            clock.monotonic.side_effect = [10.0, 10.5]
            clock.sleep.side_effect = KeyboardInterrupt()
            result = diagnose(2)
            clock.sleep.assert_called_once_with(1.5)
        self.assertEqual((result["status"], result["samples"]), ("INTERRUPTED", 1))
        saved = Path(result["directory"]) / "sample-00000.json"
        original = saved.read_bytes()
        with patch("axi.diagnostic.time", wraps=time) as clock:
            clock.monotonic.side_effect = [80.0, 81.75]
            clock.sleep.return_value = None
            resumed = diagnose(resume=result["run_id"])
            clock.sleep.assert_called_once_with(1.5)
        self.assertEqual(saved.read_bytes(), original)
        self.assertEqual((resumed["status"], resumed["samples"], resumed["elapsed"]),
                         ("FINISHED", 2, 2.25))

    def test_first_sample_past_deadline(self):
        with patch("axi.diagnostic.time", wraps=time) as clock:
            clock.monotonic.side_effect = [10.0, 12.25]
            clock.sleep.side_effect = AssertionError("no delay after deadline")
            result = diagnose(2)
            clock.sleep.assert_not_called()
        self.assertEqual((result["status"], result["samples"], result["elapsed"]),
                         ("FINISHED", 1, 2.25))
        self.assertEqual(diagnose(resume=result["run_id"])["samples"], 1)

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

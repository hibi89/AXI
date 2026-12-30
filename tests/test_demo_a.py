"""Run the offline demonstration in a separate process with no user workspace."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class DemoA(unittest.TestCase):
    def test_repair_recovery_and_readonly_selection(self):
        script = Path(__file__).resolve().parents[1] / "ci" / "demo_a.py"
        with tempfile.TemporaryDirectory() as tmp:
            output = subprocess.check_output([sys.executable, "-I", "-B", str(script)],
                                             cwd=tmp, timeout=90, text=True)
        result = json.loads(output.split("DEMO_A ", 1)[1])
        self.assertEqual(result["A"]["crash"], 83)
        self.assertEqual(result["B"]["D02-raw"]["value"]["total_cents"], 150)
        self.assertEqual(result["B"]["D03-raw"]["value"]["total_cents"], 250)
        self.assertIsNone(result["B"]["D06-raw"]["value"]["total_cents"])
        print("DEMO_A", json.dumps(result, sort_keys=True), flush=True)

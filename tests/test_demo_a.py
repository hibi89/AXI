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
        result["checked"] = len(result["B"])
        result["B"] = {k:v for k,v in result["B"].items() if k.endswith("-raw")}
        print("DEMO_A", json.dumps(result, sort_keys=True), flush=True)

    def test_transfer_rejects_warehouse_and_impossible_evidence(self):
        from axi.transfer import infer_identity, adapt_json
        mapping = dict(vendor="shop", receipt="ref", cents="minor")
        pairs = [dict(shop="a", ref="R", minor=value, warehouse=warehouse)
                 for value, warehouse in [(100, "X"), (120, "Y")]]
        with self.assertRaisesRegex(ValueError, "schema changed"):
            adapt_json(pairs, mapping)
        with self.assertRaisesRegex(ValueError, "ambiguous fields"):
            adapt_json([], dict(mapping, receipt="shop"))
        unknown = infer_identity([dict(rows=[], observed=dict(
            count=2, total_cents=220, status="OK"))])
        self.assertEqual(unknown["status"], "HOLD")
        self.assertEqual(unknown["candidates"], [])

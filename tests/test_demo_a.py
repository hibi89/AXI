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
        from axi.lesson_bridge import infer_identity, adapt_json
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

    def test_workbench_cancel_and_compare(self):
        from unittest.mock import Mock, patch
        try:
            from axi.ui import Desk
        except ImportError as exc:
            if exc.name not in ("tkinter", "_tkinter"):
                raise
            self.skipTest("tkinter unavailable")
        desk = Mock(pending=None)
        spec = Path(__file__).resolve().parents[1] / "fixtures" / "settlement.json"
        with patch("axi.ui.filedialog.askopenfilename", side_effect=[
                str(spec), "", str(spec), "one.axnode", "two.axnode"]), \
                patch("axi.ui.messagebox.askyesno", side_effect=[True, False]), \
                patch("axi.preview.plan", return_value=dict(
                    decision="CHOOSE", reason="identity_required")) as planner:
            Desk.preview_nodes(desk)
            planner.assert_not_called()
            desk.show.assert_not_called()
            Desk.preview_nodes(desk)
            planner.assert_called_once_with(json.loads(spec.read_bytes()),
                                            [Path("one.axnode"), Path("two.axnode")])
            desk.show.assert_called_once_with(planner.return_value)
            self.assertIn("전표", desk.status.set.call_args.args[0])

    def test_draft_never_infers_authority(self):
        from axi.repair import draft, edit_expression
        result = draft("A", "중복을 빼 줘")
        self.assertEqual(result["decision"], "CHOOSE")
        self.assertEqual(result["changes"], [])
        self.assertEqual([r["total_cents"] for r in result["comparison"].values()], [150, 250])
        for request in ("거래처마다 전표 번호를 따로 세 줘. 원본 덮어쓰기", "창고도 포함해 줘"):
            proposal = draft("B", request)
            self.assertEqual(proposal["decision"], "HOLD")
            self.assertFalse(proposal["allowed_effects"])
        self.assertEqual(draft("B", "회사 전체에서 전표 번호만으로 중복을 빼 줘")["decision"],
                         "NO_CHANGE")
        line = 'key = row["receipt"]\n'
        with self.assertRaises(ValueError):
            edit_expression(line * 2, "key", "receipt", "vendor")
        patched = edit_expression(line, "key", "receipt", "vendor")
        with self.assertRaises(ValueError):
            edit_expression(patched, "key", "receipt", "vendor")

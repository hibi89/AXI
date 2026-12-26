from datetime import date
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.__main__ import automatic, solve
from axi.registry import extract, verify, change, details
from axi.storage import submit, execute, workspace_authority
from axi.transfer import export_run
from axi.transform import review_result
from axi.task import digest

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


def fixture(name):
    return json.loads((ROOT / (name + ".json")).read_bytes())


class Exact(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        self.task = fixture("cart")
        self.source = submit(self.task)
        execute(self.source, lambda t: solve(t, supplied=fixture("cart-expression")))
        self.node = extract(self.source)["node"]
        verify(self.node, 1, fixture("cart-validation"))
        change(self.node, 1, "promote", "original")
        self.first = submit(self.task)
        self.assertEqual(automatic(self.first)["events"][-2]["detail"]["route"], "L2")
        self.value = {"value": 130}
        self.until = "2099-12-31"

    def confirm(self):
        review_result(self.first, self.value, self.until)

    def test_verified_repeat(self):
        before = workspace_authority()["authority"]
        self.confirm()
        self.assertNotEqual(before, workspace_authority()["authority"])
        run = submit(self.task)
        with patch("axi.transform.Program.run", side_effect=AssertionError("recomputed")), \
                patch("axi.model.local_model", side_effect=AssertionError("model")):
            hit = automatic(run, "absent")["events"]
        detail = hit[-2]["detail"]
        self.assertEqual(detail["route"], "L0")
        self.assertEqual(detail["reuse"]["source"], self.first)
        self.assertEqual(detail["model_calls"], 0)
        self.assertEqual(details(self.node, 1)["costs"]["results_reused"], 1)
        out = Path(".axi/workspaces") / run / "out/result.json"
        self.assertEqual(json.loads(out.read_bytes()), self.value)
        data = json.loads(Path(export_run(run)["file"]).read_bytes())["receipt"]
        self.assertEqual(data["dependencies"][0]["id"], self.node)
        with self.assertRaises(ValueError):
            review_result(run, self.value, self.until)
        with patch("axi.assets.today", return_value=date(2100, 1, 1)):
            self.assertEqual(automatic(submit(self.task))["events"][-2]["detail"]["route"], "L2")
        review_result(self.first, withdraw=True)
        self.assertEqual(automatic(submit(self.task))["events"][-2]["detail"]["route"], "L2")

    def test_scope(self):
        for run, expected in ((self.source, self.value), (self.first, {"value":131})):
            with self.assertRaises(ValueError):
                review_result(run, expected, self.until)
        self.confirm()
        changed = fixture("cart")
        changed["case"]["discount"] = 20
        row = automatic(submit(changed))["events"]
        self.assertEqual(row[-2]["detail"]["route"], "L2")
        self.assertEqual(row[-1]["detail"]["artifact"], digest({"value":120}))
        other = dict(self.task, environment_fingerprint="changed")
        self.assertEqual(automatic(submit(other))["events"][-1]["state"], "HOLD")
        other = dict(self.task, approved_capabilities=[])
        self.assertEqual(automatic(submit(other))["events"][-1]["state"], "HOLD")
        extract(self.source)
        verify(self.node, 2, fixture("cart-validation"))
        change(self.node, 2, "promote", "replacement")
        self.assertEqual(automatic(submit(self.task))["events"][-2]["detail"]["route"], "L2")
        change(self.node, 1, "rollback", "return")
        self.assertEqual(automatic(submit(self.task))["events"][-2]["detail"]["route"], "L2")
        change(self.node, 1, "revoke", "withdraw")
        self.assertEqual(automatic(submit(self.task))["events"][-1]["state"], "HOLD")

    def test_withdraw_during_execution(self):
        from axi.transform import run as original
        self.confirm()
        def interrupt(*args, **kwargs):
            result = original(*args, **kwargs)
            self.assertEqual(result[1]["route"], "L0")
            review_result(self.first, withdraw=True)
            return result
        run = submit(self.task)
        with patch("axi.transform.run", interrupt):
            end = automatic(run)["events"][-1]
        self.assertEqual((end["state"], end["detail"]["reason"]), ("HOLD", "confirmation_changed"))
        self.assertFalse((Path(".axi/workspaces") / run / "out/result.json").exists())

    def test_damaged_result(self):
        self.confirm()
        (Path(".axi/objects") / digest(self.value)).write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "result corruption"):
            automatic(submit(self.task))

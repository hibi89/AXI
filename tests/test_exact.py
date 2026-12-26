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
from axi.transfer import export_run, inspect_export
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

    def test_lookup_cost(self):
        import time
        from axi.transform import lookup
        samples = []
        for expected in ("L2", "L0"):
            if expected == "L0":
                self.confirm()
            for rep in range(8):
                pair = {"route": expected}
                for method in (("fresh", "shared") if rep % 2 else ("shared", "fresh")):
                    connections = []

                    def select(task, *, automatic, connection):
                        self.assertIsNotNone(connection)
                        connections.append(connection)
                        result = lookup(task, automatic=automatic,
                                        connection=connection if method == "shared" else None)
                        self.assertFalse(connection.in_transaction)
                        return result

                    run_id = submit(self.task)
                    with patch("axi.transform.lookup", select):
                        start = time.perf_counter_ns()
                        events = automatic(run_id)["events"]
                        elapsed = time.perf_counter_ns() - start
                    self.assertEqual(len(connections), 1)
                    self.assertEqual(events[-2]["detail"]["route"], expected)
                    self.assertEqual(events[-1]["detail"]["artifact"], digest(self.value))
                    self.assertEqual(events[-1]["state"], "COMPLETED")
                    pair[method] = [elapsed, events[-2]["detail"]["solve_ns"]]
                samples.append(pair)
        print("AXI_LOOKUP_NS", json.dumps(samples), flush=True)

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
        exported = Path(export_run(run)["file"])
        data = json.loads(exported.read_bytes())["receipt"]
        self.assertEqual(inspect_export(exported, self.task)["status"], "REFERENCES_MATCH")
        self.assertEqual(data["dependencies"][0]["id"], self.node)
        with self.assertRaises(ValueError):
            review_result(run, self.value, self.until)
        with patch("axi.assets.today", return_value=date(2100, 1, 1)):
            self.assertEqual(automatic(submit(self.task))["events"][-2]["detail"]["route"], "L2")
        review_result(self.first, withdraw=True)
        self.assertEqual(inspect_export(exported, self.task)["issues"][0]["issue"], "confirmation_required")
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

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_exact_menu(self):
        from axi.ui import Desk, tk
        from desktop_support import desktop_window
        window = desktop_window(self, tk)
        desk = Desk(window)
        self.addCleanup(desk.worker.shutdown)
        desk.refresh(self.first)
        expected = Path("expected.json")
        expected.write_text(json.dumps(self.value), encoding="utf8")
        with patch("axi.ui.filedialog.askopenfilename", return_value=str(expected)), \
                patch("axi.ui.simpledialog.askstring", return_value=self.until), \
                patch("axi.ui.messagebox.askyesno", return_value=True):
            desk.review_menu.invoke(0)
            self.assertIn("CONFIRMED", desk.view.get("1.0", "end"))
            self.assertEqual(automatic(submit(self.task))["events"][-2]["detail"]["route"], "L0")
            desk.review_menu.invoke(1)
            self.assertIn("WITHDRAWN", desk.view.get("1.0", "end"))
            self.assertEqual(automatic(submit(self.task))["events"][-2]["detail"]["route"], "L2")

    def test_exact_cost(self):
        import time
        for n in (2, 500):
            task = fixture("cart")
            task["objective"] = task["requirements"][0]["text"] = "Sum each price after a discount, floor each at zero."
            expr = {"expression": "sum([max(0,x-discount) for x in prices])"}
            if n == 2:
                source = submit(task)
                execute(source, lambda t: solve(t, supplied=expr))
                name = extract(source)["node"]
                checks = [[{"prices":[5], "discount":7}, 0], [{"prices":[9,7], "discount":1}, 14],
                          [{"prices":[], "discount":0}, 0]]
                verify(name, 1, checks)
                change(name, 1, "promote", "cost")
            task["case"] = {"prices": list(range(1, n+1)), "discount": 1}
            expected = {"value": n*(n-1)//2}
            original = submit(task)
            automatic(original)
            before = time.perf_counter_ns()
            review_result(original, expected, self.until)
            setup = time.perf_counter_ns()-before
            pairs = []
            for i in range(8):
                pair = {}
                for arm in (["L2", "L0"] if i % 2 else ["L0", "L2"]):
                    run = submit(task)
                    start = time.perf_counter_ns()
                    result = automatic(run) if arm == "L0" else execute(run, solve)
                    wall = time.perf_counter_ns() - start
                    metrics, end = result["events"][-2:]
                    self.assertEqual(metrics["detail"]["route"], arm)
                    self.assertEqual(metrics["detail"]["model_calls"], 0)
                    self.assertEqual(end["detail"]["artifact"], digest(expected))
                    pair[arm] = [wall, metrics["detail"]["solve_ns"]]
                pairs.append(pair)
            print("EXACT_NS", json.dumps(dict(n=n, confirm=setup, pairs=pairs)), flush=True)

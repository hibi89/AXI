import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from axi.__main__ import automatic, solve
from axi.registry import extract, verify, change
from axi.storage import submit, execute, retry_held, report, scan_held, ledger
from axi.transform import preflight, _lookup, review_result
from axi.task import digest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/preflight/v1"


def fixture(name):
    return json.loads((ROOT / "fixtures" / (name+".json")).read_bytes())


class Preflight(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.task = fixture("cart")

    def promote(self):
        run = submit(self.task)
        execute(run, lambda t: solve(t, supplied=fixture("cart-expression")))
        node = extract(run)["node"]
        verify(node, 1, fixture("cart-validation"))
        change(node, 1, "promote", "synthetic")

    def held(self, task):
        run = submit(task)
        self.assertEqual(automatic(run)["events"][-1]["state"], "HOLD")
        return run

    def test_paired(self):
        cases = json.loads((DATA / "inputs.json").read_bytes())
        tasks = []
        for case in cases:
            prices = case["prices"]
            if isinstance(prices, str):
                prices = [2**95] * (2 if prices == "two_large_ints" else 1)
            task = dict(self.task, case=dict(prices=prices, discount=case["discount"]))
            tasks.append((self.held(task), task))
        self.assertEqual([case["id"] for case in cases], list(range(1, 15)))
        self.promote()
        rows, computed = [], []
        for source, task in tasks:
            with ledger() as db:
                db.execute("BEGIN")
                start = time.perf_counter_ns()
                body, _, _ = _lookup(db, task, True)
                lookup_ns = time.perf_counter_ns() - start
            self.assertIsNotNone(body)
            other = submit(task)
            try:
                automatic(other)
            except ValueError:
                pass
            baseline = report(other)["events"][-1]["state"]
            start = time.perf_counter_ns()
            preview = retry_held(source)
            preview_ns = time.perf_counter_ns() - start
            accepted = preview["status"] == "READY"
            value = None
            if accepted:
                run = retry_held(source, approve=preview["evidence"])["run_id"]
                events = automatic(run)["events"]
                self.assertEqual(events[-1]["state"], "COMPLETED")
                self.assertEqual(events[-2]["detail"]["model_calls"], 0)
                key = events[-1]["detail"]["artifact"]
                self.assertEqual(key, preview["check"]["result_digest"])
                value = json.loads((Path(".axi/objects") / key).read_bytes())["value"]
            computed.append(value)
            rows.append(dict(case=len(rows)+1, baseline=baseline, accepted=accepted,
                             lookup_ns=lookup_ns, preview_ns=preview_ns,
                             check_ns=preview["check"]["elapsed_ns"], reason=preview.get("reason")))
        expected = json.loads((DATA / "answers.json").read_bytes())
        expected = [2**95-1 if x == "large_minus_one" else x for x in expected]
        for row in rows:
            print("PREFLIGHT_CASE", json.dumps(row), flush=True)
        self.assertEqual(computed, expected)
        self.assertEqual([r["accepted"] for r in rows], [x is not None for x in expected])
        self.assertEqual([r["baseline"] for r in rows],
                         ["FAILED" if x is None else "COMPLETED" for x in expected])

    def test_scan(self):
        first = self.held(self.task)
        bad = self.held(dict(self.task, case=dict(prices=["private"], discount=10)))
        last = self.held(dict(self.task, approved_capabilities=[]))
        self.promote()
        before = {p for p in Path(".axi/objects").iterdir()}
        with patch("axi.__main__.Ollama", side_effect=AssertionError("model")):
            a = scan_held(2)
            b = scan_held(2, a["next_before"])
        self.assertEqual([i["held_id"] for i in a["items"]+b["items"]], [last,bad,first])
        self.assertEqual([a["ready"], b["ready"]], [0, 1])
        self.assertEqual(a["items"][1]["reason"], "input_type")
        self.assertNotIn("private", json.dumps(a))
        self.assertEqual(retry_held(bad, approve="0"*64)["status"], "HOLD")
        self.assertEqual(before, set(Path(".axi/objects").iterdir()))
        with ledger() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM tasks").fetchone()[0], 4)
        with self.assertRaises(ValueError):
            scan_held(26)

    def test_drift(self):
        first = self.held(self.task)
        self.promote()
        plan = retry_held(first)
        run = retry_held(first, approve=plan["evidence"])["run_id"]
        with patch("axi.transform.Program.run", return_value=333):
            last = automatic(run)["events"][-1]
        self.assertEqual(last["state"], "HOLD")
        self.assertEqual(last["detail"]["reason"], "preflight_result_changed")
        self.assertFalse((Path(".axi/workspaces") / run / "out/result.json").exists())

    def test_limits(self):
        for expr, reason in (("1//0", "input_arithmetic"), ("prices[100]", "input_missing"),
                             ("range(513)", "expression_rejected")):
            result = preflight(self.task, {"plan":{"expression":expr}}, None)
            self.assertEqual(result["reason"], reason)
        wrong = preflight(self.task, {"plan":{"expression":"0"}}, None)
        self.assertEqual(wrong["status"], "PASS")
        self.assertFalse(wrong["semantic_check"])
        self.assertNotEqual(wrong["result_digest"], digest({"value":130}))

    def test_confirmed_without_evaluation(self):
        first = self.held(self.task)
        self.promote()
        source = submit(self.task)
        automatic(source)
        review_result(source, {"value":130}, "2099-12-31")
        with patch("axi.transform.Program.run", side_effect=AssertionError("unexpected computation")):
            preview = retry_held(first)
            self.assertEqual(preview["check"]["instructions"], 0)
            child = retry_held(first, approve=preview["evidence"])["run_id"]
            self.assertEqual(automatic(child)["events"][-2]["detail"]["route"], "L0")

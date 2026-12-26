from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.__main__ import automatic, solve
from axi.audit import activity, inspect_store
from axi.registry import extract, verify, change
from axi.storage import submit, execute, retry_held, report, control, ledger
from axi.transform import review_result

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


def fixture(name):
    return json.loads((ROOT / (name + ".json")).read_bytes())


class RetryHeld(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.task = fixture("cart")
        self.original = submit(self.task)
        self.prior = automatic(self.original)
        self.assertEqual(self.prior["events"][-1]["state"], "HOLD")

    def activate(self):
        source = submit(self.task)
        execute(source, lambda t: solve(t, supplied=fixture("cart-expression")))
        self.node = extract(source)["node"]
        verify(self.node, 1, fixture("cart-validation"))
        self.assertEqual(retry_held(self.original)["reason"], "not_promoted")
        change(self.node, 1, "promote", "synthetic")

    def enqueue(self):
        plan = retry_held(self.original)
        self.assertEqual(plan["status"], "READY")
        result = retry_held(self.original, approve=plan["evidence"])
        self.assertEqual(result["status"], "QUEUED")
        return result["run_id"]

    def test_serialized(self):
        self.assertEqual(retry_held(self.original)["reason"], "not_promoted")
        self.activate()
        before = activity()
        token = retry_held(self.original)["evidence"]
        self.assertEqual(activity(), before)
        self.assertEqual(retry_held(self.original, approve="0"*64)["reason"], "refresh_required")
        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(lambda _: retry_held(self.original, approve=token), range(8)))
        self.assertCountEqual([o["status"] for o in outcomes], ["QUEUED"]+["EXISTING"]*7)
        child, = {o["run_id"] for o in outcomes}
        with self.assertRaises(ValueError):
            execute(child, lambda t: solve(t, supplied=fixture("cart-expression")))
        with patch("axi.__main__.Ollama", side_effect=AssertionError("model requested")):
            events = automatic(child, "unused")["events"]
        self.assertEqual(events[0]["detail"]["retry_source"], self.original)
        self.assertEqual(events[-2]["detail"]["route"], "L2")
        self.assertEqual(events[-2]["detail"]["model_calls"], 0)
        self.assertEqual(events[-1]["state"], "COMPLETED")
        self.assertEqual(retry_held(self.original)["state"], "COMPLETED")
        self.assertEqual(report(self.original), self.prior)
        self.assertEqual(inspect_store()["status"], "CLEAN")
        print("RETRY_RACE", json.dumps(dict(requests=8, queued=1, existing=7,
              route=events[-2]["detail"]["route"], calls=events[-2]["detail"]["model_calls"])), flush=True)

    def test_cancel_and_revoke(self):
        self.activate()
        old = retry_held(self.original)["evidence"]
        control(self.enqueue(), "cancel")
        self.assertEqual(retry_held(self.original, approve=old)["status"], "HOLD")
        child = self.enqueue()
        change(self.node, 1, "revoke", "retire")
        with patch("axi.__main__.Ollama", side_effect=AssertionError("model requested")):
            last = automatic(child, "unused")["events"][-1]
        self.assertEqual(last["state"], "HOLD")
        self.assertEqual(last["detail"]["reason"], "retry_plan_changed")
        self.assertNotIn("artifact", last["detail"])
        self.assertEqual(retry_held(child)["source"], self.original)
        self.assertEqual(retry_held(self.original)["reason"], "not_promoted")

    def test_exact(self):
        self.activate()
        initial = retry_held(self.original)
        source = submit(self.task)
        automatic(source)
        review_result(source, {"value": 130}, "2099-12-31")
        self.assertEqual(retry_held(self.original, approve=initial["evidence"])["reason"], "refresh_required")
        run = self.enqueue()
        events = automatic(run)["events"]
        self.assertEqual(events[-2]["detail"]["route"], "L0")
        self.assertEqual(events[-1]["detail"]["artifact"], report(source)["events"][-1]["detail"]["artifact"])

    def test_withdraw_during_run(self):
        from axi.transform import run
        self.activate()
        child = self.enqueue()
        def interrupted(*args, **kwargs):
            result = run(*args, **kwargs)
            change(self.node, 1, "revoke", "between evaluation and publication")
            return result
        with patch("axi.transform.run", side_effect=interrupted):
            last = automatic(child)["events"][-1]
        self.assertEqual(last["detail"]["reason"], "retry_plan_changed")
        self.assertFalse((Path(".axi/workspaces") / child / "out/result.json").exists())

    def test_denied(self):
        for task, reason in [(fixture("research.evidence"), "review_input"),
                             (dict(self.task, approved_capabilities=[]), "missing_write_grant")]:
            run = submit(task)
            automatic(run)
            self.assertEqual(retry_held(run)["reason"], reason)
        with ledger() as db:
            db.execute("UPDATE tasks SET hash='changed' WHERE id=?", (self.original,))
        self.assertEqual(retry_held(self.original)["status"], "HOLD")
        with self.assertRaises(ValueError):
            retry_held(self.original, approve="0"*64)

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_retry_ui(self):
        from desktop_support import desktop_window
        from axi.ui import Desk, tk
        self.activate()
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        desk.refresh(self.original)
        with patch("axi.ui.messagebox.askyesno", side_effect=[False, True]):
            desk.retry_held()
            self.assertEqual(retry_held(self.original)["status"], "READY")
            desk.retry_held()
        self.assertEqual(retry_held(self.original)["run_id"], desk.selected())
        self.assertEqual(report(desk.selected())["events"][-1]["state"], "QUEUED")

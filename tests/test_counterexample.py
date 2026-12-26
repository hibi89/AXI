import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.__main__ import automatic, solve
from axi.registry import extract, verify, change
from axi.storage import execute, submit, workspace_authority, report
from axi.transform import counterexample, review_result, revalidate
from axi.task import digest

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


def fixture(name):
    return json.loads((ROOT / (name + ".json")).read_bytes())


class Feedback(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        self.task = fixture("cart")
        self.probes = fixture("cart-validation")
        self.node = self.draft(True)
        verify(self.node, 1, self.probes)
        change(self.node, 1, "promote", "synthetic")
        self.other = dict(self.task, case=dict(prices=[2,3,4], discount=1))
        self.run = submit(self.other)
        self.trace = automatic(self.run)
        self.correct = {"value": 8}
        self.preview = counterexample(self.run, self.correct)
        self.assertEqual(self.preview["status"], "MISMATCH")

    def draft(self, bad):
        task = submit(self.task)
        program = fixture("cart-expression")
        if bad:
            program["expression"] += " if len(prices)<3 else 0"
        execute(task, lambda t: solve(t, supplied=program))
        return extract(task)["node"]

    def quarantine(self):
        return counterexample(self.run, self.correct, approve=self.preview["evidence"])

    def test_repair(self):
        self.draft(False)
        verify(self.node, 2, self.probes)
        before = workspace_authority()
        self.assertEqual(counterexample(self.run, {"value":0})["status"], "MATCH")
        with self.assertRaises(ValueError):
            counterexample(self.run, {"value":7}, approve=self.preview["evidence"])
        self.assertEqual(workspace_authority(), before)
        self.assertEqual(self.quarantine()["status"], "QUARANTINED")
        self.assertNotEqual(workspace_authority(), before)
        self.assertEqual(report(self.run), self.trace)
        self.assertEqual(automatic(submit(self.other))["events"][-1]["state"], "HOLD")
        with self.assertRaisesRegex(ValueError, "counterexamples"):
            change(self.node, 2, "promote", "stale draft")
        self.draft(True)
        corrections = [(self.run, self.correct)]
        self.assertEqual(verify(self.node, 3, self.probes, corrections=corrections)["state"], "quarantined")
        self.draft(False)
        for omitted in ([], [(self.run, {"value":9})]):
            with self.assertRaises(ValueError):
                verify(self.node, 4, self.probes, corrections=omitted)
        passed = verify(self.node, 4, self.probes, corrections=corrections)
        self.assertEqual((passed["passed"], passed["n"]), (5,5))
        change(self.node, 4, "promote", "fixed")
        final = automatic(submit(self.other))["events"][-1]
        self.assertEqual(final["detail"]["artifact"], digest(self.correct))
        pair = [self.other["case"],8]
        new = [[{"prices":[10], "discount":1},9], [{"prices":[6],"discount":1},5],
               [{"prices":[2],"discount":1},1]]
        self.assertEqual(revalidate(self.node, 4, self.probes+[pair], new)["state"], "promoted")
        print("CORRECTED_CASE", json.dumps(dict(baseline=0, corrected=8, checks=5, fresh=3)), flush=True)

    def test_cached(self):
        review_result(self.run, {"value":0}, "2099-12-31")
        repeat = submit(self.other)
        self.assertEqual(automatic(repeat)["events"][-2]["detail"]["route"], "L0")
        preview = counterexample(repeat, self.correct)
        self.assertEqual(preview["route"], "L0")
        with self.assertRaises(ValueError):
            counterexample(repeat, self.correct, approve=self.preview["evidence"])
        counterexample(repeat, self.correct, approve=preview["evidence"])
        self.assertEqual(automatic(submit(self.other))["events"][-1]["state"], "HOLD")

    def test_stale(self):
        change(self.node, 1, "revoke", "stale")
        self.assertEqual(counterexample(self.run, self.correct)["status"], "HOLD")
        with self.assertRaises(ValueError):
            self.quarantine()

    def test_corruption_and_rollback(self):
        before = workspace_authority()
        with patch("axi.transform.timed_event", side_effect=RuntimeError("injected")):
            with self.assertRaises(RuntimeError):
                self.quarantine()
        self.assertEqual(workspace_authority(), before)
        key = self.trace["events"][-1]["detail"]["artifact"]
        (Path(".axi/objects") / key).write_bytes(b"{}")
        self.assertEqual(counterexample(self.run, self.correct)["status"], "HOLD")
        with self.assertRaises(ValueError):
            self.quarantine()
        self.assertEqual(workspace_authority(), before)

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_feedback_ui(self):
        from axi.ui import Desk, tk
        from desktop_support import desktop_window
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        desk.refresh(self.run)
        Path("answer.json").write_text(json.dumps(self.correct), encoding="utf8")
        with patch("axi.ui.filedialog.askopenfilename", return_value="answer.json"), \
                patch("axi.ui.messagebox.askyesno", side_effect=[False, True]):
            desk.counterexample()
            self.assertEqual(counterexample(self.run, self.correct)["status"], "MISMATCH")
            desk.counterexample()
            self.assertEqual(json.loads(desk.view.get("1.0", "end"))["status"], "QUARANTINED")

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from axi.audit import inspect_store
from axi.backend import solve_settlement
from axi.storage import control, execute, ledger, record, report, submit
from axi.task import canonical, digest

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


class SubmissionIntegrity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        self.task = json.loads((ROOT / "settlement.json").read_bytes())
        self.run = submit(self.task)

    def replace_spec(self, run, spec):
        updated = json.loads(canonical(spec))
        updated["objective"] = "Changed after submission"
        if updated["family"] == "backend.transform":
            updated["requirements"][0]["text"] = updated["objective"]
        with ledger() as db:
            db.execute("UPDATE tasks SET spec=?,hash=? WHERE id=?",
                       (canonical(updated), digest(updated), run))

    def test_before_any_solver(self):
        transform = json.loads((ROOT / "cart.json").read_bytes())
        for run, task in [(self.run, self.task), (submit(transform), transform)]:
            self.replace_spec(run, task)
            solver = Mock()
            with self.assertRaisesRegex(ValueError, "submission changed"):
                execute(run, solver)
            solver.assert_not_called()
            self.assertEqual(len(report(run)["events"]), 1)
        self.assertEqual([i["code"] for i in inspect_store()["issues"]], ["submission_mismatch"] * 2)

    def test_changed_during_solve(self):
        def changed(task):
            solved = solve_settlement(task)
            self.replace_spec(self.run, task)
            return solved
        with self.assertRaisesRegex(ValueError, "submission changed"):
            execute(self.run, changed)
        self.assertEqual(report(self.run)["events"][-1]["state"], "FAILED")
        self.assertFalse(Path(".axi/objects").exists())
        self.assertFalse((Path(".axi/workspaces") / self.run / self.task["output_schema"]["path"]).exists())

    def test_resume_uses_initial_receipt(self):
        control(self.run, "pause")
        control(self.run, "resume")
        self.assertEqual(execute(self.run, solve_settlement)["events"][-1]["state"], "COMPLETED")
        self.assertEqual(inspect_store()["status"], "CLEAN")

    def test_missing_artifact_and_non_result_hold(self):
        other = submit(self.task)
        with ledger() as db:
            record(db, self.run, "COMPLETED", {})
            record(db, other, "HOLD", {"reason": "no model"})
        self.assertEqual(inspect_store()["issues"],
                         [{"code": "artifact_unavailable", "subject": self.run}])

from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest

from axi.__main__ import automatic, main
from axi.audit import activity
from axi.storage import submit, report, control, ledger, record

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


class Activity(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)

    def add(self, name="settlement", **options):
        task = json.loads((ROOT / (name+".json")).read_bytes())
        task.update(options)
        return submit(task)

    def mixed(self):
        ready = self.add()
        automatic(ready)
        denied = self.add(approved_capabilities=[])
        automatic(denied)
        disputed = self.add("research.evidence")
        automatic(disputed)
        failed = self.add("workflow.events", case={"events": [{"id":"SECRET_001", "order":"x", "state":"done"}]})
        with self.assertRaises(ValueError):
            automatic(failed)
        cancelled = self.add()
        control(cancelled, "cancel")
        return [ready, denied, disputed, failed, cancelled]

    def test_outcomes(self):
        runs = self.mixed()
        prior = [report(r) for r in runs]
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["activity"]), 0)
        result = json.loads(out.getvalue())
        self.assertNotIn("SECRET_001", out.getvalue())
        self.assertNotIn("example.test", out.getvalue())
        self.assertEqual(result["status"], "OK")
        items = result["items"][::-1]
        self.assertEqual([i["run_id"] for i in items], runs)
        self.assertEqual([i["state"] for i in items], ["COMPLETED", "HOLD", "HOLD", "FAILED", "CANCELLED"])
        self.assertEqual([i["reason"] for i in items], [None, "missing_write_grant", "disputed", "ValueError", None])
        self.assertEqual([i["model_calls"] for i in items], [0, 0, 0, 0, None])
        self.assertEqual([i["route"] for i in items], ["L1", None, "L1", None, None])
        group = next(x for x in result["groups"] if x["family"] == "backend.settlement")
        self.assertEqual(group["states"], dict(COMPLETED=1, HOLD=1, CANCELLED=1))
        self.assertEqual([group["known_calls"], group["model_calls"], group["timed"]], [2, 0, 2])
        self.assertEqual(group["median_ns"], (items[0]["attempt_ns"]+items[1]["attempt_ns"])/2)
        self.assertEqual([report(r) for r in runs], prior)
        print("ACTIVITY_MIX", json.dumps([i["reason"] for i in items]), flush=True)

    def test_corrupt(self):
        ready, denied, *rest = self.mixed()
        path = Path(".axi/objects") / report(ready)["events"][-1]["detail"]["artifact"]
        path.unlink()
        with ledger() as db:
            db.execute("UPDATE tasks SET hash='changed' WHERE id=?", (denied,))
        with redirect_stdout(StringIO()):
            self.assertEqual(main(["activity"]), 3)
        result = activity()
        self.assertEqual(result["status"], "CHECK")
        self.assertEqual({i["run_id"] for i in result["items"] if i["state"]=="UNVERIFIED"}, {ready, denied})
        self.assertFalse(any(i["state"]=="COMPLETED" for i in result["items"]))

    def test_paging(self):
        runs = [self.add() for _ in range(6)]
        one = activity(3)
        automatic(runs[0])
        two = activity(3, before=one["next_before"], snapshot=one["snapshot"])
        self.assertEqual([i["run_id"] for i in one["items"] + two["items"]], runs[::-1])
        self.assertIsNone(two["groups"][0]["model_calls"])
        self.assertEqual(two["items"][-1]["state"], "QUEUED")
        self.assertEqual(activity()["items"][0]["state"], "COMPLETED")
        with self.assertRaises(ValueError):
            activity(101)

    def test_untrusted_reason(self):
        run = self.add()
        with ledger() as db:
            record(db, run, "FAILED", {"reason":"private details", "route":"private data"})
        value = activity()
        self.assertNotIn("private", json.dumps(value))
        self.assertIsNone(value["items"][0]["model_calls"])
        self.assertEqual(value["items"][0]["reason"], "other")

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_desk(self):
        from desktop_support import desktop_window
        from axi.ui import Desk, tk
        runs = self.mixed()
        window = desktop_window(self, tk)
        desk = Desk(window)
        self.addCleanup(desk.worker.shutdown)
        desk.activity()
        panel = desk.activity_panel
        window.update_idletasks()
        self.assertEqual(len(panel.summary.get_children()), 3)
        panel.focus.set(True)
        panel.draw()
        self.assertEqual(list(panel.links.values()), [runs[3], runs[2], runs[1]])
        panel.rows.selection_set(panel.rows.get_children()[1])
        panel.open()
        self.assertEqual(desk.selected(), runs[2])
        panel.win.destroy()

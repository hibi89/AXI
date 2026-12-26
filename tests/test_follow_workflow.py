from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.__main__ import automatic
from axi.storage import append_workflow, submit, report, control, ledger
from axi.audit import inspect_store

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


def batch(*states):
    return dict(events=[dict(id=x, order="A", state=x) for x in states])


class FollowWorkflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.task = json.loads((ROOT / "workflow.events.json").read_bytes())
        self.task["case"] = batch("open")
        self.parent = submit(self.task)
        self.base = automatic(self.parent)

    def test_follow(self):
        follow = batch("open", "approved", "approved")
        self.assertEqual(append_workflow(self.parent, batch("open"))["status"], "UNCHANGED")
        child = append_workflow(self.parent, follow)
        self.assertEqual([child[k] for k in ("status", "added", "duplicates")], ["QUEUED", 1, 2])
        run = child["run_id"]
        self.assertEqual(report(run)["events"][0]["detail"]["workflow_parent"], self.parent)
        self.assertEqual(automatic(run)["events"][-1]["state"], "COMPLETED")
        self.assertEqual(append_workflow(self.parent, follow), dict(status="EXISTING", run_id=run))
        conflict = append_workflow(self.parent, batch("cancelled"))
        self.assertEqual(conflict, dict(status="CONFLICT", run_id=run))
        end = append_workflow(run, batch("done"))
        key = automatic(end["run_id"])["events"][-1]["detail"]["artifact"]
        self.assertEqual(json.loads((Path(".axi/objects") / key).read_bytes()),
                         dict(states={"A": "done"}, applied=3, duplicates=2))
        self.assertEqual(report(self.parent), self.base)
        self.assertEqual(inspect_store()["status"], "CLEAN")

    def test_competing(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(lambda x: append_workflow(self.parent, batch(x)),
                                     ["approved", "cancelled"] * 4))
        self.assertEqual(len({x["run_id"] for x in outcomes}), 1)
        self.assertCountEqual([x["status"] for x in outcomes],
                              ["QUEUED"] + ["EXISTING"] * 3 + ["CONFLICT"] * 4)
        old = outcomes[0]["run_id"]
        control(old, "cancel")
        fresh = append_workflow(self.parent, batch("cancelled"))
        self.assertNotEqual(fresh["run_id"], old)
        self.assertEqual(automatic(fresh["run_id"])["events"][-1]["state"], "COMPLETED")

    def test_reject(self):
        for bad in (batch(), batch("done"), batch("cancelled", "approved"),
                    dict(events=[dict(id="open", order="B", state="open")])):
            with self.assertRaises(ValueError):
                append_workflow(self.parent, bad)
        with ledger() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM tasks").fetchone()[0], 1)
        run = append_workflow(self.parent, batch("approved"))["run_id"]
        key = self.base["events"][-1]["detail"]["artifact"]
        (Path(".axi/objects") / key).write_bytes(b"{}")
        with self.assertRaises(ValueError):
            automatic(run)
        self.assertEqual(len(report(run)["events"]), 1)
        with self.assertRaises(ValueError):
            append_workflow(self.parent, batch("approved"))

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_desk_follow(self):
        from axi.ui import Desk, tk
        window = tk.Tk()
        self.addCleanup(window.destroy)
        self.addCleanup(window.update_idletasks)
        desk = Desk(window)
        self.addCleanup(desk.worker.shutdown)
        desk.refresh(self.parent)
        Path("more.json").write_text(json.dumps(batch("approved")), encoding="utf8")
        with patch("axi.ui.filedialog.askopenfilename", return_value="more.json"):
            desk.follow_workflow()
            child = json.loads(desk.view.get("1.0", "end"))
        self.assertEqual(child["status"], "QUEUED")
        self.assertEqual(child["run_id"], desk.selected())

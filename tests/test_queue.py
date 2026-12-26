import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import time
import unittest

from axi.__main__ import main
from axi.storage import ledger, queue_page, record
from axi.task import canonical, digest, parse

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


class Queue(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        self.task = json.loads((ROOT / "cart.json").read_bytes())

    def fill(self, db, n):
        raw = canonical(self.task)
        sha = digest(self.task)
        for i in range(n):
            key = f"{i:032x}"
            db.execute("INSERT INTO tasks VALUES(?,?,?)", (key, raw, sha))
            for state in ("QUEUED", "PAUSED", "QUEUED"):
                record(db, key, state, {"task_digest": sha})

    def test_snapshot(self):
        with ledger() as db:
            self.fill(db, 123)
            first = queue_page(db)
            record(db, "0"*32, "PAUSED", {})
            second = queue_page(db, first["next_before"], first["snapshot"])
            last = queue_page(db, second["next_before"], first["snapshot"])
            self.assertIsNone(last["next_before"])
            items = first["items"] + second["items"] + last["items"]
            self.assertEqual([i["run_id"] for i in items], [f"{k:032x}" for k in reversed(range(123))])
            self.assertTrue(all(i["state"] == "QUEUED" for i in items))
            with self.assertRaises(ValueError):
                queue_page(db, limit=101)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["queue", "--limit", "1"]), 0)
        current = json.loads(output.getvalue())["items"]
        self.assertEqual((current[0]["run_id"], current[0]["state"]), ("0"*32, "PAUSED"))
        self.assertNotIn("prices", str(current))

    def test_cost(self):
        with ledger() as db:
            self.fill(db, 1200)
            def old():
                rows = db.execute("SELECT t.id,t.spec,r.state FROM tasks t JOIN receipts r ON "
                                  "r.seq=(SELECT max(seq) FROM receipts WHERE id=t.id) ORDER BY r.seq DESC")
                return [(run, parse(spec)["family"], state) for run,spec,state in rows]
            def page():
                return [(x["run_id"], x["family"], x["state"]) for x in queue_page(db)["items"]]
            expected = old()[:50]
            self.assertEqual(page(), expected)
            pairs = []
            for i in range(8):
                pair = {}
                for method in ((old,page) if i % 2 else (page,old)):
                    start = time.perf_counter_ns()
                    rows = method()
                    pair[method.__name__] = time.perf_counter_ns()-start
                    self.assertEqual(rows[:50], expected)
                pairs.append(pair)
            print("QUEUE_TIMES", json.dumps(pairs), flush=True)

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_navigation(self):
        from axi.ui import Desk, tk
        with ledger() as db:
            self.fill(db, 53)
        window = tk.Tk()
        self.addCleanup(window.destroy)
        self.addCleanup(window.update_idletasks)
        desk = Desk(window)
        self.addCleanup(desk.worker.shutdown)
        self.assertEqual(len(desk.queue.get_children()), 50)
        desk.older.invoke()
        self.assertEqual(len(desk.queue.get_children()), 3)
        self.assertTrue(desk.older.instate(["disabled"]))
        desk.newer.invoke()
        self.assertEqual(len(desk.queue.get_children()), 50)
        desk.refresh("0"*32)
        self.assertEqual(desk.selected(), "0"*32)

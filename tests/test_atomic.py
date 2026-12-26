import os
import json
import subprocess
import sys
import tempfile
import time
import unittest
from argparse import Namespace
from pathlib import Path

from axi.backend import solve_settlement
from axi.diagnostic import synthetic
from axi.node import operate, write_package
from axi.registry import change, details, extract, verify
from axi.storage import execute, submit
from axi.task import digest


from unittest.mock import patch
from axi import graph
from axi.storage import ledger


class Atomic(unittest.TestCase):
    def test_same_host(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        base = Path(tmp.name)
        for n in (3, 50, 500):
            task = synthetic()
            task["case"]["rows"] = [dict(vendor="shop", receipt=str(i), cents=i+1) for i in range(n)]
            expected = digest(dict(status="OK", count=n, total_cents=n*(n+1)//2))
            cached = base / f"cached{n}"
            cached.mkdir()
            os.chdir(cached)
            source = submit(task)
            execute(source, solve_settlement)
            before = time.perf_counter_ns()
            node = extract(source, "compact.v2")["node"]
            verify(node, 1)
            change(node, 1, "promote", "scale")
            package = Path(write_package(node)["file"]).resolve()
            setup = time.perf_counter_ns() - before
            pairs = []
            for i in range(9):
                pair = {}
                for arm in (["step", "atomic"] if i % 2 else ["atomic", "step"]):
                    os.chdir(cached)
                    run = submit(task)
                    method = graph._reuse_complete if arm == "atomic" else lambda *args: None
                    with patch.object(graph, "_reuse_complete", method):
                        start = time.perf_counter_ns()
                        result = operate(Namespace(file=package, run_id=run, op="run"))
                        elapsed = time.perf_counter_ns()-start
                    metrics, final = result["events"][-2:]
                    detail = metrics["detail"]
                    self.assertEqual(final["detail"]["artifact"], expected)
                    self.assertEqual(detail["route"], "AXNODE")
                    self.assertEqual(detail["model_calls"], 0)
                    if i:
                        self.assertEqual(sum(bool(s["reused_run"]) for s in detail["steps"]), 3)
                        self.assertEqual(sum(bool(s.get("atomic_copy")) for s in detail["steps"]),
                                         3 if arm == "atomic" else 0)
                    pair[arm] = [elapsed, detail["solve_ns"]]
                pairs.append(pair)
            print("ATOMIC_NS", json.dumps(dict(n=n, setup=setup, cold=pairs[0], pairs=pairs[1:])))

            # Failure during the second insertion must leave no partial copy.
            run = submit(task)
            with ledger() as db:
                db.execute("""CREATE TRIGGER stop_copy BEFORE INSERT ON dependency_keys
                              WHEN NEW.name='single' BEGIN SELECT RAISE(ABORT,'stop copy'); END""")
            import sqlite3
            with self.assertRaisesRegex(sqlite3.IntegrityError, "stop copy"):
                operate(Namespace(file=package, run_id=run, op="run"))
            with ledger() as db:
                for table in ("dependency_keys", "checkpoints"):
                    self.assertEqual(db.execute(f"SELECT COUNT(*) FROM {table} WHERE run=?",
                                                (run,)).fetchone(), (0,))
                db.execute("DROP TRIGGER stop_copy")
            retry = operate(Namespace(file=package, run_id=run, op="run", resume=True))
            self.assertEqual(retry["events"][-1]["detail"]["artifact"], expected)

    def test_atomic_corruption_and_partial_change(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        task = synthetic()
        source = submit(task)
        execute(source, solve_settlement)
        node = extract(source, "compact.v2")["node"]
        verify(node, 1)
        change(node, 1, "promote", "integrity test")
        package = Path(write_package(node)["file"])
        def run():
            return operate(Namespace(file=package, run_id=submit(task), op="run"))
        original = run()["run_id"]
        with ledger() as db:
            db.execute("UPDATE checkpoints SET value='[123]' WHERE run=? AND name='single'", (original,))
        with self.assertRaisesRegex(ValueError, "corrupt previous checkpoint"):
            run()
        task["case"]["rows"][-1]["cents"] = 75
        changed = run()
        self.assertEqual(changed["events"][-1]["detail"]["artifact"],
                         digest(dict(status="OK", count=2, total_cents=175)))
        steps = changed["events"][-2]["detail"]["steps"]
        self.assertFalse(any(s.get("atomic_copy") for s in steps))
        self.assertEqual([s["name"] for s in steps if s["reused_run"]], ["key"])

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from axi.audit import inspect_store
from axi.backend import solve_settlement
from axi.diagnostic import synthetic
from axi.registry import change, extract, registry, state, verify
from axi.storage import execute, submit


class CrashRecovery(unittest.TestCase):
    def test_exit_between_activation_and_history(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        run = submit(synthetic())
        execute(run, solve_settlement)
        for version, strategy in enumerate(("split.v1", "compact.v2"), 1):
            node = extract(run, strategy)["node"]
            self.assertEqual(verify(node, version)["state"], "validated")
        change(node, 1, "promote", "initial")
        script = """
import os, sys
import axi.registry as r
original = r.event
def interrupt(db, node, version, action, evidence):
    if action == "promoted" and version == 2:
        assert db.execute("SELECT version FROM active WHERE node=?", (node,)).fetchone() == (2,)
        os._exit(61)
    original(db, node, version, action, evidence)
r.event = interrupt
r.change(sys.argv[1], 2, "promote", "interrupted")
"""
        proc = subprocess.run([sys.executable, "-I", "-c", script, node], timeout=30)
        self.assertEqual(proc.returncode, 61)
        with registry() as db:
            self.assertEqual(db.execute("SELECT version FROM active WHERE node=?", (node,)).fetchone(), (1,))
            self.assertEqual(state(db, node, 1), "promoted")
            self.assertEqual(state(db, node, 2), "validated")
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
        self.assertEqual(inspect_store()["status"], "CLEAN")
        self.assertEqual(change(node, 2, "promote", "retry")["previous"], 1)
        self.assertEqual(change(node, 1, "rollback", "restore")["previous"], 2)
        self.assertEqual(inspect_store()["status"], "CLEAN")

    def test_exit_after_first_checkpoint(self):
        from argparse import Namespace
        from axi.node import operate, write_package
        from axi.storage import report
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        source = submit(synthetic())
        baseline = execute(source, solve_settlement)
        node = extract(source, "compact.v2")["node"]
        verify(node, 1)
        change(node, 1, "promote", "checkpoint test")
        package = Path(write_package(node)["file"])
        run = submit(synthetic())
        script = """
import os, sys
from argparse import Namespace
from pathlib import Path
import axi.graph as graph
from axi.node import operate
original = graph.gate
def interrupt(db, run):
    original(db, run)
    if db.execute("SELECT COUNT(*) FROM checkpoints WHERE run=?", (run,)).fetchone() == (1,):
        os._exit(62)
graph.gate = interrupt
operate(Namespace(file=Path(sys.argv[1]), op="run", run_id=sys.argv[2]))
"""
        proc = subprocess.run([sys.executable, "-I", "-c", script, str(package), run], timeout=30)
        self.assertEqual(proc.returncode, 62)
        self.assertEqual(report(run)["events"][-1]["state"], "RUNNING")
        resumed = operate(Namespace(file=package, op="run", run_id=run, resume=True))
        self.assertEqual([s["restored"] for s in resumed["events"][-2]["detail"]["steps"]],
                         [True, False, False])
        self.assertEqual(resumed["events"][-1]["detail"]["artifact"],
                         baseline["events"][-1]["detail"]["artifact"])
        self.assertEqual(inspect_store()["status"], "CLEAN")

import json
import os
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from axi import graph
from axi.backend import apply, compile_plan, solve_settlement
from axi.bench import cases
from axi.node import operate, write_package
from axi.registry import change, extract, verify
from axi.storage import submit, execute, report

SPEC = Path(__file__).resolve().parents[1] / "fixtures" / "settlement.json"


class Graph(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.task = json.loads(SPEC.read_bytes())

    def test_invalid(self):
        for i, deps in ((0, ["finish"]), (3, ["missing"]), (5, ["total"]), (5, ["count", "total"])):
            nodes = graph.graph()
            nodes[i][2] = deps
            with self.assertRaises(ValueError):
                graph.schedule(nodes, "receipt")

    def test_differential(self):
        for _, _, case in cases():
            values = {}
            plan = compile_plan(case)
            for name, op, deps in graph.schedule(graph.graph(), case["identity"]):
                values[name] = graph.operate(op, [values[d] for d in deps], case, plan)
            self.assertEqual(values["finish"], apply(case, plan))
            self.assertEqual("compound" in values, case["identity"] == "vendor_receipt")

    def test_interrupt_and_resume(self):
        run = submit(self.task)
        execute(run, solve_settlement)
        name = extract(run)["node"]
        verify(name, 1)
        change(name, 1, "promote", "test")
        args = Namespace(op="run", file=Path(write_package(name)["file"]), run_id=submit(self.task))
        original = graph.operate
        def interrupt(op, *args):
            if op == "COUNT":
                raise KeyboardInterrupt()
            return original(op, *args)
        with patch.object(graph, "operate", interrupt), self.assertRaises(KeyboardInterrupt):
            operate(args)
        self.assertEqual(report(args.run_id)["events"][-1]["state"], "RUNNING")
        args.resume = True
        event = operate(args)["events"][-2]
        self.assertEqual([s["restored"] for s in event["detail"]["steps"]],
                         [True, True, True, False, False])
        with self.assertRaises(ValueError):
            operate(args)

    def test_process_exit_after_write(self):
        import subprocess
        import sys
        from axi.storage import exclusive
        run = submit(self.task)
        execute(run, solve_settlement)
        name = extract(run)["node"]
        verify(name, 1)
        change(name, 1, "promote", "test")
        path = Path(write_package(name)["file"])
        run = submit(self.task)
        code = """
import os, sys
from pathlib import Path
from argparse import Namespace
import axi.storage as store
from axi.node import operate
original = store.Broker.execute
def stop(*args):
    original(*args)
    os._exit(55)
store.Broker.execute = stop
operate(Namespace(op="run", file=Path(sys.argv[1]), run_id=sys.argv[2]))
"""
        child = subprocess.run([sys.executable, "-I", "-c", code, path, run], timeout=15)
        self.assertEqual(child.returncode, 55)
        self.assertEqual(report(run)["events"][-1]["state"], "EVALUATING")
        args = Namespace(op="run", file=path, run_id=run, resume=True)
        with exclusive(run), self.assertRaises(OSError):
            operate(args)
        output = Path(".axi/workspaces") / run / self.task["output_schema"]["path"]
        before = output.stat().st_mtime_ns
        result = operate(args)
        self.assertEqual(result["events"][-1]["state"], "COMPLETED")
        self.assertEqual(before, output.stat().st_mtime_ns)
        self.assertTrue(all(step["restored"] for step in result["events"][-2]["detail"]["steps"]))

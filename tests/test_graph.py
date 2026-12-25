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

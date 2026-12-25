import json
import os
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from axi.__main__ import solve
from axi.audit import inspect_store
from axi.model import Ollama
from axi.node import operate, write_package
from axi.registry import change, extract, verify
from axi.storage import submit, execute, report

FIX = Path(__file__).resolve().parents[1] / "fixtures"


class Transform(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.task = json.loads((FIX / "cart.json").read_bytes())
        self.manual = json.loads((FIX / "cart-expression.json").read_bytes())
        self.checks = json.loads((FIX / "cart-validation.json").read_bytes())

    def learn(self, source=None):
        run = submit(self.task)
        execute(run, lambda task: solve(task, supplied=source or self.manual))
        return extract(run)["node"]

    def test_roundtrip(self):
        name = self.learn()
        self.assertEqual(verify(name, 1, self.checks)["state"], "validated")
        with self.assertRaises(NotImplementedError):
            execute(submit(self.task), solve)
        change(name, 1, "promote", "review")
        path = Path(write_package(name)["file"])
        self.task["case"] = {"prices": [15, 23, 65], "discount": 20}
        result = operate(Namespace(file=path, op="run", run_id=submit(self.task)))
        entry = result["events"][-2]["detail"]
        self.assertEqual((entry["route"], entry["model_calls"]), ("AXNODE", 0))
        file = Path(".axi/objects") / result["events"][-1]["detail"]["artifact"]
        self.assertEqual(json.loads(file.read_bytes()), {"value": 83})
        self.assertEqual(inspect_store()["status"], "CLEAN")
        self.assertEqual(execute(submit(self.task), solve)["events"][-2]["detail"]["route"], "L2")
        self.task["environment_fingerprint"] = "changed"
        with self.assertRaises(PermissionError):
            operate(Namespace(file=path, op="run", run_id=submit(self.task)))
        self.task["environment_fingerprint"] = "cpu"
        change(name, 1, "revoke", "test")
        with self.assertRaises(PermissionError):
            operate(Namespace(file=path, op="run", run_id=submit(self.task)))

    def test_quarantine(self):
        name = self.learn({"expression": "130"})
        with self.assertRaises(ValueError):
            verify(name, 1, [self.checks[0]] * 3)
        with self.assertRaises(ValueError):
            verify(name, 1, self.checks + [[self.task["case"], 130]])
        self.assertEqual(verify(name, 1, self.checks)["state"], "quarantined")
        with self.assertRaises(ValueError):
            change(name, 1, "promote", "deny")

    def test_model_candidate(self):
        calls = []
        def fixture(payload, timeout):
            calls.append(payload["prompt"])
            return {"done": True, "response": json.dumps(self.manual)}
        adapter = Ollama("fixture", transport=fixture)
        run = submit(self.task)
        execute(run, lambda task: solve(task, adapter), adapter)
        self.assertNotIn("90", calls[0])
        self.assertEqual(report(run)["events"][-2]["detail"]["model_calls"], 1)
        name = extract(run)["node"]
        verify(name, 1, self.checks)
        change(name, 1, "promote", "test")
        self.task["case"]["discount"] = 40
        second = Ollama("fixture", transport=fixture)
        self.assertEqual(solve(self.task, second)[0]["value"], 100)
        self.assertEqual(len(calls), 1)
        self.task["objective"] = self.task["requirements"][0]["text"] = "changed terms"
        with self.assertRaises(NotImplementedError):
            solve(self.task)

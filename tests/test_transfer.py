import json
import os
import subprocess
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from axi.__main__ import solve
from axi.assets import reference, register
from axi.node import write_package, operate
from axi.registry import change, extract, verify
from axi.storage import execute, submit
from axi.task import digest
from axi.transfer import export_run, inspect_export

FIX = Path(__file__).resolve().parents[1] / "fixtures"


class Transfer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.spec = json.loads((FIX / "settlement.json").read_bytes())
        self.target = Path(tmp.name) / "new desk"
        self.target.mkdir()

    def test_no_authority(self):
        self.spec["task_id"] = "never-export-this-id"
        rates = register(json.loads((FIX / "adjustments.json").read_bytes()))
        self.spec["input_refs"] = [reference(rates, "receipt")]
        first = submit(self.spec)
        execute(first, solve)
        name = extract(first)["node"]
        verify(name, 1)
        change(name, 1, "promote", "first")
        run = submit(self.spec)
        operate(Namespace(op="run", run_id=run, file=Path(write_package(name)["file"])))
        path = Path(export_run(run)["file"]).absolute()
        raw = path.read_text()
        for private in ("never-export-this-id", "shop", "out/result.json", "duplicate", "total_cents"):
            self.assertNotIn(private, raw)
        self.assertEqual(inspect_export(path, self.spec)["status"], "REFERENCES_MATCH")
        change(name, 1, "revoke", "withdraw")
        self.assertEqual(inspect_export(path, self.spec)["issues"][0]["issue"], "no_approval")
        os.chdir(self.target)
        result = inspect_export(path, self.spec)
        self.assertEqual(result["trust"], "UNASSESSED")
        self.assertEqual([item["issue"] for item in result["issues"]], ["missing", "missing"])
        self.assertFalse(Path(".axi").exists())

    def test_compare_after_move(self):
        run = submit(self.spec)
        execute(run, solve)
        out = subprocess.check_output([sys.executable, "-I", "-m", "axi", "export", "--run", run,
                                       "--redacted", "--include-result"])
        path = Path(json.loads(out)["file"]).resolve()
        result = json.loads(path.read_text())
        self.assertEqual(result["receipt"]["result"]["total_cents"], 150)
        os.chdir(self.target)
        review = json.loads(subprocess.check_output(
            [sys.executable, "-I", "-m", "axi", "inspect-export", path,
             "--spec", FIX / "settlement.json"]))
        self.assertFalse(Path(".axi").exists())
        self.assertEqual(review["status"], "REFERENCES_MATCH")
        rerun = execute(submit(self.spec), solve)
        self.assertEqual(review["artifact_sha256"], rerun["events"][-1]["detail"]["artifact"])
        result["receipt"]["result"]["total_cents"] = 999
        result["sha256"] = digest(result["receipt"])
        path.write_text(json.dumps(result))
        with self.assertRaisesRegex(ValueError, "result digest"):
            inspect_export(path, self.spec)

    def test_operator_program_not_implicitly_trusted(self):
        task = json.loads((FIX / "cart.json").read_bytes())
        program = json.loads((FIX / "cart-expression.json").read_bytes())
        run = submit(task)
        execute(run, lambda spec: solve(spec, supplied=program))
        path = Path(export_run(run)["file"])
        self.assertNotIn("sum(prices)", path.read_text())
        self.assertEqual(inspect_export(path, task)["issues"], [{"issue": "operator_program_required"}])

import json
import os
import tempfile
import time
import unittest
from argparse import Namespace
from pathlib import Path

from axi.assets import reference, register, withdraw
from axi.backend import solve_settlement
from axi.diagnostic import synthetic
from axi.node import operate, write_package
from axi.registry import extract, verify, change
from axi.storage import submit, execute, report
from axi.task import digest


class AssetProcedureMatrix(unittest.TestCase):
    def test_two_rates_two_graphs(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        fixture = Path(__file__).resolve().parents[1] / "fixtures" / "adjustments.json"
        spec = json.loads(fixture.read_bytes())
        refs = [reference(register(dict(spec, values={"shop": n})), "receipt") for n in (5, -10)]
        source = submit(synthetic())
        execute(source, solve_settlement)
        for version, strategy in enumerate(("split.v1", "compact.v2"), 1):
            before = time.perf_counter_ns()
            name = extract(source, strategy)["node"]
            verify(name, version)
            change(name, version, "promote", "matrix")
            package = Path(write_package(name)["file"])
            preparation = time.perf_counter_ns() - before
            for index in (0, 1, 1, 0):
                task = dict(synthetic(), input_refs=[refs[index]])
                start = time.perf_counter_ns()
                run = submit(task)
                result = operate(Namespace(file=package, op="run", run_id=run))
                elapsed = time.perf_counter_ns() - start
                metrics, last = result["events"][-2:]
                m = metrics["detail"]
                total = [160, 130][index]
                self.assertEqual(last["state"], "COMPLETED")
                self.assertEqual(last["detail"]["artifact"], digest(dict(status="OK", count=2, total_cents=total)))
                self.assertEqual(m["model_calls"], 0)
                self.assertEqual(m["lock"]["version"], version)
                self.assertEqual(m["asset_lock"]["version"], index + 1)
                print("MATRIX_NS", json.dumps(dict(strategy=strategy, rate=index+1, total=total,
                    prepare_once=preparation, elapsed=elapsed, solve=m["solve_ns"],
                    steps=len(m["steps"]), reused=sum(bool(s["reused_run"]) for s in m["steps"]))))
        withdraw("rates", 1)
        run = submit(dict(synthetic(), input_refs=[refs[0]]))
        with self.assertRaises(PermissionError):
            operate(Namespace(file=package, op="run", run_id=run))
        self.assertEqual(report(run)["events"][-1]["state"], "HOLD")

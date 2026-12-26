import json
import os
from pathlib import Path
import tempfile
import time
import unittest

from axi.__main__ import automatic, solve
from axi.registry import change, details, extract, lifecycle, verify
from axi.storage import execute, submit
from axi.task import digest

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


class Lifecycle(unittest.TestCase):
    def test_complete_intervals(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)

        def read(name):
            return json.loads((ROOT / (name + ".json")).read_bytes())

        task, program, checks = map(read, ("cart", "cart-expression", "cart-validation"))
        times = {}

        def timed(key, fn, *args):
            start = time.perf_counter_ns()
            result = fn(*args)
            times[key] = time.perf_counter_ns()-start
            return result

        def run(route):
            run_id = submit(task)
            trace = (automatic(run_id) if route == "L2" else
                     execute(run_id, lambda t: solve(t, supplied=program)))["events"]
            self.assertEqual(trace[-2]["detail"]["route"], route)
            self.assertEqual(trace[-2]["detail"]["model_calls"], 0)
            self.assertEqual(trace[-1]["state"], "COMPLETED")
            self.assertEqual(trace[-1]["detail"]["artifact"], digest({"value": 130}))
            return run_id

        src = timed("source", run, "L1")
        node = timed("extract", extract, src)["node"]
        timed("verify", verify, node, 1, checks)
        timed("promote", change, node, 1, "promote", "test")
        for rep in range(8):
            for route in (("L1", "L2") if rep % 2 else ("L2", "L1")):
                timed(route + str(rep), run, route)
        timed("refresh_extract", extract, src)
        timed("refresh_verify", verify, node, 2, checks)
        timed("refresh_promote", change, node, 2, "promote", "test")
        timed("rollback", change, node, 1, "rollback", "test")
        info = details(node, 1)
        costs = info["costs"]
        self.assertEqual(costs["uses"], 8)
        life = costs["lifecycle"]
        self.assertEqual(life["missing_operations"], 0)
        self.assertEqual(life["source_run"], src)
        self.assertGreater(life["version_bytes"], 0)
        self.assertGreater(life["first_activation_ns"], costs["source"]["attempt_ns"])
        self.assertEqual(life["accounted_ns"], life["registry_ns"] + costs["source"]["attempt_ns"]
                         + costs["use_totals"]["attempt_ns"])
        self.assertGreater(life["accounted_ns"], life["first_activation_ns"])
        self.assertLessEqual(life["accounted_ns"], sum(times.values()))
        self.assertEqual(details(node, 2)["costs"]["lifecycle"]["source_run"], src)
        # Older events have no timing. Never treat an absent charge as zero.
        history = info["events"]
        del history[-1]["evidence"]["operation_ns"]
        legacy = lifecycle(info["version"], history, costs)
        self.assertIsNone(legacy["first_activation_ns"])
        self.assertIsNone(legacy["accounted_ns"])
        self.assertEqual(legacy["missing_operations"], 1)
        print("AXI_LIFETIME_NS", json.dumps(times), flush=True)

import json
import os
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


class Costs(unittest.TestCase):
    def test_paired(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        base = Path(tmp.name)
        plain, cached = base / "plain", base / "cached"
        plain.mkdir()
        cached.mkdir()
        task = synthetic()
        expected = digest(dict(status="OK", count=2, total_cents=150))
        os.chdir(cached)
        source = submit(task)
        execute(source, solve_settlement)
        node = extract(source, "compact.v2")["node"]
        verify(node, 1)
        change(node, 1, "promote", "measurement")
        package = Path(write_package(node)["file"]).resolve()
        pairs = []
        for i in range(21):
            pair = {}
            for arm in (["plain", "cached"] if i % 2 else ["cached", "plain"]):
                os.chdir(plain if arm == "plain" else cached)
                run = submit(task)
                start = time.perf_counter_ns()
                result = (execute(run, solve_settlement) if arm == "plain" else
                          operate(Namespace(file=package, run_id=run, op="run")))
                pair[arm] = time.perf_counter_ns() - start
                metrics, final = result["events"][-2:]
                self.assertEqual(final["detail"]["artifact"], expected)
                self.assertEqual(metrics["detail"]["route"], "L1" if arm == "plain" else "AXNODE")
                self.assertEqual(metrics["detail"]["model_calls"], 0)
            if i:
                pairs.append(pair)
        print("PAIRS_NS", json.dumps(pairs))
        os.chdir(cached)
        report = json.loads(subprocess.check_output(
            [sys.executable, "-I", "-m", "axi", "experience", "details", node, "1"]))
        self.assertEqual(report["events"][0]["action"], "promoted")
        cost = report["costs"]
        self.assertEqual(cost["uses"], 21)
        self.assertEqual(cost["steps_reused"], 60)
        self.assertEqual(cost["use_totals"]["calls"], 0)
        self.assertGreater(cost["source"]["attempt_ns"], 0)
        self.assertGreater(cost["use_totals"]["attempt_ns"], cost["use_totals"]["solve_ns"])
        extract(source)
        verify(node, 2)
        change(node, 2, "promote", "replacement")
        execute(submit(task), solve_settlement)
        self.assertEqual(details(node, 2)["costs"]["uses"], 1)
        self.assertEqual(details(node, 1)["costs"], cost)

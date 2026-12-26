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


class Scale(unittest.TestCase):
    def test_scale(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        base = Path(tmp.name)
        for n in (3, 50, 500):
            task = synthetic()
            task["case"]["rows"] = [dict(vendor="shop", receipt=str(i), cents=i+1) for i in range(n)]
            expected = digest(dict(status="OK", count=n, total_cents=n*(n+1)//2))
            plain, cached = base / f"plain{n}", base / f"cached{n}"
            plain.mkdir()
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
                for arm in (["plain", "cached"] if i % 2 else ["cached", "plain"]):
                    os.chdir(plain if arm == "plain" else cached)
                    run = submit(task)
                    start = time.perf_counter_ns()
                    result = (execute(run, solve_settlement) if arm == "plain" else
                              operate(Namespace(file=package, run_id=run, op="run")))
                    elapsed = time.perf_counter_ns()-start
                    metrics, final = result["events"][-2:]
                    detail = metrics["detail"]
                    self.assertEqual(final["detail"]["artifact"], expected)
                    self.assertEqual(detail["route"], "L1" if arm == "plain" else "AXNODE")
                    self.assertEqual(detail["model_calls"], 0)
                    if arm == "cached":
                        self.assertEqual(sum(bool(s["reused_run"]) for s in detail["steps"]), 3 if i else 0)
                    pair[arm] = [elapsed, detail["solve_ns"]]
                pairs.append(pair)
            print("SCALE_NS", json.dumps(dict(n=n, setup=setup, cold=pairs[0], pairs=pairs[1:])))

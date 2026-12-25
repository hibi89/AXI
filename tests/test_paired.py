import json
import os
import tempfile
import unittest
from pathlib import Path

from axi.backend import solve_settlement
from axi.registry import change, extract, verify
from axi.storage import execute, submit
from axi.paired import compare, break_even, aggregate


class Paired(unittest.TestCase):
    def test_cost(self):
        self.assertEqual(break_even(12, 6, 1, True), 3)
        self.assertIsNone(break_even(None, 6, 1, True))
        self.assertIsNone(break_even(12, 6, 7, True))
        self.assertIsNone(break_even(12, 6, 1, False))
        with self.assertRaises(ValueError):
            aggregate([dict(id="1", arm="B0")])

    def test_pairs(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.getcwd()
            try:
                os.chdir(tmp)
                task = json.loads((Path(__file__).resolve().parents[1] / "fixtures" /
                                   "settlement.json").read_bytes())
                run = submit(task)
                execute(run, solve_settlement)
                name = extract(run)["node"]
                verify(name, 1)
                change(name, 1, "promote", "test")
                self.assertEqual(compare("model", None, "test")["status"], "NOT_RUN")
                sample = compare("deterministic", None, "test", repetitions=3)
                print("PAIRED_FIXTURE", json.dumps(sample))
                for group in sample["results"].values():
                    self.assertEqual(group["n"], 120)
                    self.assertEqual(group["passed"], 120)
                    self.assertEqual(group["calls"], 0)
                rows = (Path(".axi/runs") / sample["run_id"] / "results.jsonl").read_text().splitlines()
                self.assertEqual(len(rows), 720)
                self.assertEqual(sum(json.loads(r)["route"] == "graph" for r in rows), 90)
                self.assertEqual(sum(json.loads(r)["route"] == "fused" for r in rows), 90)
            finally:
                os.chdir(old)

    def test_select_one_arm(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            for arm in ("B2", "B3", "B4", "B5"):
                output = subprocess.check_output(
                    [sys.executable, "-I", "-m", "axi", "bench", "run", "--suite", "backend",
                     "--arm", arm, "--mode", "deterministic"], cwd=tmp, timeout=30)
                summary = json.loads(output)
                self.assertEqual(list(summary["results"]), [arm])
                self.assertEqual(summary["selected"]["n"], 40)
                log = Path(tmp) / ".axi/runs" / summary["run_id"] / "results.jsonl"
                self.assertEqual(len(log.read_text().splitlines()), 40)

import json
import os
import tempfile
import unittest
from pathlib import Path

from axi.bench import bench, cases
from axi.task import digest


class Bench(unittest.TestCase):
    def test_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.getcwd()
            try:
                os.chdir(tmp)
                absent = bench("B0", "model", None, "test")
                active = bench("B0", "deterministic", None, "test")
                self.assertEqual(absent["counts"]["NOT_RUN"], 40)
                self.assertIsNone(absent["model_calls"])
                self.assertEqual(active["counts"]["PASS"], 40)
                self.assertEqual(active["model_calls"], 0)
                self.assertIsNone(active["model_arm"])
                self.assertNotEqual(absent["run_id"], active["run_id"])
                root = Path(".axi/runs") / active["run_id"]
                rows = [json.loads(line) for line in (root / "results.jsonl").read_text().splitlines()]
                self.assertEqual(digest(rows), active["result_hash"])
                self.assertEqual(len({r["input_hash"] for r in rows}), 40)
                self.assertEqual(digest(list(cases())), active["split_hash"])
            finally:
                os.chdir(old)

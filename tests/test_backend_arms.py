import json
import os
import tempfile
import unittest
from pathlib import Path

from axi import backend40 as bench
from axi.__main__ import solve
from axi.arms import freeze, find
from axi.model import Ollama
from axi.registry import extract, verify, change
from axi.storage import submit, execute

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "benchmarks/backend40"


class ArmTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)
        self.requests, _ = bench.read_file(SUITE / "requests.json")
        self.req = self.requests[0]
        self.expression = "stock-units if 1<=units<=stock else None"
        task = json.loads((ROOT / "fixtures/cart.json").read_bytes())
        task["objective"] = task["requirements"][0]["text"] = self.req["request"]
        task["case"] = {"stock": 25, "units": 7}
        run = submit(task)
        execute(run, lambda t: solve(t, supplied={"expression": self.expression}))
        self.node = extract(run)["node"]
        verify(self.node, 1, [[{"stock": 10, "units": 1}, 9], [{"stock": 3, "units": 3}, 0],
                               [{"stock": 2, "units": -1}, None], [{"stock": 2, "units": 5}, None]])
        change(self.node, 1, "promote", "synthetic calibration")
        self.entries = freeze(self.requests)

    def test_replay(self):
        summary = bench.run(SUITE, "replay", None, "compare", "test")
        self.assertEqual(summary["denominator"], 360)
        self.assertEqual(summary["counts"], {"PASS": 9, "FAILED": 0, "NOT_RUN": 351})
        log = Path(".axi/runs") / summary["run_id"] / "results.jsonl"
        rows = [json.loads(r) for r in log.read_text().splitlines()]
        self.assertEqual([r["route"] for r in rows if r["arm"] == "B5" and r["status"] == "PASS"],
                         ["axnode", "compiled-reuse", "compiled-reuse"])
        self.assertTrue(all(r["usage"] is None for r in rows if r["status"] == "NOT_RUN"))
        self.assertIsNone(find(dict(self.req, split="validation"), self.entries))
        self.assertIsNone(find(dict(self.req, request="changed"), self.entries))
        print("REPLAY_COVERAGE", json.dumps(summary["groups"]))

    def test_blind_comparison(self):
        prompts = []
        def fake(payload, timeout):
            prompts.append(payload["prompt"])
            return dict(done=True, response=json.dumps({"expression": self.expression}))
        def provider(model, limit):
            return Ollama(model, limit=limit, transport=fake)
        summary = bench.run(SUITE, "model", "fixture", "compare", "test", repeats=1, provider=provider)
        self.assertEqual(len(prompts), 237)
        self.assertEqual(summary["denominator"], 240)
        self.assertEqual(summary["counts"], {"PASS": 6, "FAILED": 234, "NOT_RUN": 0})
        self.assertEqual(sum("Prior approved" in x for x in prompts), 1)
        self.assertEqual(summary["groups"]["B2"]["calls"], 40)
        self.assertEqual(summary["groups"]["B5"]["calls"], 39)
        self.assertIsNone(summary["groups"]["B0"]["eval_tokens"])

        pairs = summary["paired_vs_B0"]
        for arm, data in pairs.items():
            self.assertEqual((data["observed"], data["both_pass"], data["both_failed"]), (40, 1, 39))
            self.assertEqual((data["gained"], data["lost"]), (0, 0))
            self.assertEqual(data["savings"]["calls"], 0 if arm in ("B1", "B2") else 1/40)
            self.assertIsNone(data["savings"]["eval_tokens"])
        print("PAIRED_FIXTURE", json.dumps(pairs), flush=True)

    def test_pinned_revoke(self):
        change(self.node, 1, "revoke", "test")
        result = bench.measure(self.req, [({"stock": 8, "units": 2}, 6)], "replay", {}, None,
                               "B5", None, self.entries, {})
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["usage"], [])

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from axi.backend40 import run
from axi.bench import bench
from axi.paired import compare
from axi.model import ModelError

ROOT = Path(__file__).resolve().parents[1] / "benchmarks/backend40"
ITEM = dict(name="fake:latest", size=1024, digest="1"*64, quantization="Q4")
PLAN = dict(key=["receipt"], duplicate="once", conflict="hold")


class Session(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)

    def results(self, summary):
        folder = Path(".axi/runs") / summary["run_id"]
        manifest = json.loads((folder / "manifest.json").read_bytes())
        self.assertEqual(manifest["weights"], summary["weights"])
        return [json.loads(line) for line in (folder / "results.jsonl").read_bytes().splitlines()]

    def test_backend_change(self):
        with patch("axi.model.local_model", side_effect=[ITEM, ITEM, ITEM, dict(ITEM, digest="2"*64)]) as check, \
                patch("axi.model.http.client.HTTPConnection") as connection:
            reply = connection.return_value.getresponse.return_value
            reply.status = 200
            reply.read.return_value = json.dumps(dict(model="fake:latest", done=True, response=json.dumps(dict(expression="1")))).encode()
            result = run(ROOT, "model", "fake", "compare", "test", repeats=2)
            self.assertEqual(check.call_count, 4)
            self.assertEqual(connection.return_value.request.call_count, 1)
        rows = self.results(result)
        self.assertEqual(len(rows), 480)
        self.assertEqual(result["hold"], "model_changed")
        self.assertFalse(result["model_identity_verified"])
        self.assertEqual(result["model_calls"], 1)
        self.assertEqual(result["counts"]["NOT_RUN"], 478)
        self.assertEqual(rows[1]["status"], "FAILED")
        self.assertEqual(rows[1]["errors"], ["model_changed"])
        self.assertTrue(all(r["usage"] is None for r in rows[2:]))

    def test_settlement_change(self):
        for runner in (lambda: bench("B0", "model", "fake", "test"),
                       lambda: compare("model", "fake", "test", repetitions=1)):
            with patch("axi.model.local_model", side_effect=[ITEM, ITEM, ITEM, dict(ITEM, size=1025)]), \
                    patch("axi.model.http.client.HTTPConnection") as connection:
                reply = connection.return_value.getresponse.return_value
                reply.status = 200
                reply.read.return_value = json.dumps(dict(model="fake:latest", done=True, response=json.dumps(PLAN))).encode()
                result = runner()
            rows = self.results(result)
            self.assertEqual(result["attempted_calls"], 1)
            self.assertEqual(rows[1]["status"], "FAILED")
            self.assertTrue(all(r["status"] == "NOT_RUN" for r in rows[2:]))
            self.assertFalse(result["model_identity_verified"])

    def test_change_during_generation(self):
        with patch("axi.model.local_model", side_effect=[ITEM, ITEM, dict(ITEM, size=1025)]), \
                patch("axi.model.http.client.HTTPConnection") as connection:
            reply = connection.return_value.getresponse.return_value
            reply.status = 200
            reply.read.return_value = json.dumps(dict(model="fake:latest", done=True,
                                                      response='{"expression":"1"}')).encode()
            result = run(ROOT, "model", "fake", "compare", "test", repeats=1)
        rows = self.results(result)
        self.assertEqual(result["hold"], "model_changed")
        self.assertEqual(result["model_calls"], 1)
        self.assertFalse(result["model_identity_verified"])
        self.assertEqual(rows[0]["status"], "FAILED")
        self.assertIsNone(rows[0]["candidate_hash"])
        self.assertFalse(rows[0]["usage"][0]["identity_verified"])
        self.assertEqual(result["counts"]["NOT_RUN"], 239)
        for comparison in result["paired_vs_B0"].values():
            self.assertEqual(comparison["missing"], 40)
            self.assertIsNone(comparison["savings"])

    def test_pin_disagreement_prevents_all_generations(self):
        with patch("axi.model.http.client.HTTPConnection") as connection:
            reply = connection.return_value.getresponse.return_value
            reply.status = 200
            reply.read.return_value = json.dumps(dict(models=[
                dict(ITEM, details=dict(format="gguf", quantization_level="Q4"))])).encode()
            result = run(ROOT, "model", "fake:latest@sha256:" + "2"*64, "compare", "test", repeats=1)
            connection.return_value.request.assert_called_once_with("GET", "/api/tags")
        self.assertEqual(result["hold"], "model_pin_mismatch")
        self.assertEqual(result["counts"]["NOT_RUN"], 240)
        self.assertFalse(result["model_identity_verified"])

    def test_unavailable(self):
        with patch("axi.model.local_model", side_effect=ModelError("unavailable")) as check:
            summary = run(ROOT, "model", "fake", "compare", "test", repeats=1)
            self.assertEqual(check.call_count, 1)
        self.assertIsNone(summary["model_calls"])
        self.assertEqual(summary["counts"]["NOT_RUN"], 240)
        self.assertEqual(summary["hold"], "unavailable")
        self.assertTrue(all(r["usage"] is None for r in self.results(summary)))

    def test_stable_across_arms(self):
        with patch("axi.model.local_model", return_value=ITEM) as check, \
                patch("axi.model.http.client.HTTPConnection") as connection:
            reply = connection.return_value.getresponse.return_value
            reply.status = 200
            reply.read.return_value = json.dumps(dict(model="fake:latest", done=True, response=json.dumps(dict(expression="1")))).encode()
            summary = run(ROOT, "model", "fake", "compare", "test", repeats=1)
        self.assertEqual(check.call_count, 481)
        self.assertEqual(summary["model_calls"], 240)
        self.assertTrue(summary["model_identity_verified"])
        self.assertGreater(summary["counts"]["FAILED"], 0)
        self.assertEqual(summary["counts"]["NOT_RUN"], 0)
        self.assertEqual(len(summary["groups"]), 6)
        self.assertEqual(len(summary["paired_vs_B0"]), 5)
        for comparison in summary["paired_vs_B0"].values():
            self.assertEqual(comparison["observed"], 40)
            self.assertEqual(comparison["savings"]["calls"], 0)
            self.assertIsNone(comparison["savings"]["eval_tokens"])
        self.assertTrue(all(r["usage"][0]["weights"] == ITEM for r in self.results(summary)))

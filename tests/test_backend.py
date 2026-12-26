import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from axi.backend import apply, candidate, compile_plan, solve_settlement
from axi.evaluate import grade
from axi.model import ModelError, Ollama
from axi.storage import execute, report, submit

SOURCE = Path(__file__).resolve().parents[1] / "fixtures" / "settlement.json"


class Backend(unittest.TestCase):
    def setUp(self):
        self.task = json.loads(SOURCE.read_bytes())
        self.case = self.task["case"]
        self.plan = compile_plan(self.case)

    def test_conflict_and_policy(self):
        self.assertEqual(apply(self.case, self.plan)["total_cents"], 150)
        self.case["rows"][1].update(vendor="other", cents=120)
        conflict = apply(self.case, self.plan)
        self.assertEqual(conflict["status"], "HOLD")
        self.assertTrue(grade(self.case, conflict)["correct"])
        self.case["identity"] = "vendor_receipt"
        with self.assertRaises(ValueError):
            apply(self.case, self.plan)
        fresh = apply(self.case, compile_plan(self.case))
        self.assertEqual(fresh, dict(status="OK", total_cents=270, count=3))
        self.assertTrue(grade(self.case, fresh)["correct"])
        self.assertTrue(grade(self.case, conflict)["critical_failure"])

    def test_wrong_type(self):
        self.case["rows"] = [{"vendor": "x", "receipt": "A", "cents": 1}]
        self.assertFalse(grade(self.case, dict(status="OK", total_cents=True, count=1))["correct"])
        self.case["rows"][0]["cents"] = True
        with self.assertRaises(ValueError):
            compile_plan(self.case)

    def test_budget_and_retry(self):
        calls = []
        def transport(payload, timeout):
            calls.append(payload["prompt"])
            return {"done": True, "response": json.dumps(self.plan if len(calls) > 1 else {}),
                    "eval_count": 5}
        model = Ollama("fixture", limit=2, transport=transport)
        _, result = candidate(self.case, model, retry=True)
        self.assertTrue(grade(self.case, result)["correct"])
        self.assertNotIn("total_cents", calls[0])
        self.assertEqual(sum(x["eval_tokens"] for x in model.history), 10)
        with self.assertRaisesRegex(ModelError, "budget"):
            model.generate("more")
        self.assertEqual(len(calls), 2)

    def test_http(self):
        with patch("axi.model.http.client.HTTPConnection") as conn:
            reply = conn.return_value.getresponse.return_value
            reply.status = 200
            inventory = json.dumps({"models": [dict(name="fixture:latest", size=123,
                digest="a"*64, details=dict(format="gguf", quantization_level="Q4"))]}).encode()
            reply.read.side_effect = [inventory, json.dumps({"model": "fixture:latest", "done": True,
                                          "response": json.dumps(self.plan)}).encode(), inventory]
            result, metrics = solve_settlement(self.task, Ollama("fixture"))
            self.assertEqual(result["total_cents"], 150)
            self.assertEqual(metrics["model_calls"], 1)
            self.assertIsNone(metrics["usage"][0]["eval_tokens"])
            self.assertEqual(conn.call_count, 3)
            for call in conn.call_args_list:
                self.assertEqual(call.args, ("127.0.0.1", 11434))
                self.assertLessEqual(call.kwargs["timeout"], 30)
            self.assertEqual(metrics["usage"][0]["weights"]["digest"], "a"*64)
            reply.read.side_effect = None
            reply.status = 500
            reply.read.return_value = b"out of memory"
            with self.assertRaisesRegex(ModelError, "oom"):
                with patch("axi.model.local_model", return_value={"name": "fixture:latest"}):
                    Ollama("fixture").generate("case")

    def test_malformed(self):
        for raw in ("bad", "[]", '{"key":1,"key":2}'):
            model = Ollama("fixture", transport=lambda *_: dict(done=True, response=raw))
            with self.assertRaisesRegex(ModelError, "malformed"):
                candidate(self.case, model)

    def test_failure_receipt(self):
        def timeout(*args):
            raise TimeoutError()
        with tempfile.TemporaryDirectory() as tmp:
            old = os.getcwd()
            try:
                os.chdir(tmp)
                model = Ollama("fixture", transport=timeout)
                run = submit(self.task)
                with self.assertRaises(ModelError):
                    execute(run, lambda t: solve_settlement(t, model), model)
                event = report(run)["events"][-1]
                self.assertEqual(event["state"], "FAILED")
                self.assertEqual(event["detail"]["reason"], "timeout")
                self.assertEqual(len(event["detail"]["usage"]), 1)
                self.task["case"]["rows"][0]["cents"] += 1
                run = submit(self.task)
                self.assertEqual(execute(run, solve_settlement)["events"][-1]["state"], "HOLD")
            finally:
                os.chdir(old)

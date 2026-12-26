import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from axi.__main__ import automatic, solve
from axi.assets import register, reference, withdraw
from axi.model import ModelError
from axi.registry import extract, verify, change
from axi.storage import submit, execute, report
from axi.task import digest
from axi.transfer import export_run


def fixture(name):
    return json.loads((Path(__file__).resolve().parents[1] / "fixtures" / (name + ".json")).read_bytes())


class Automatic(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)

    def test_no_network(self):
        with patch("axi.model.http.client.HTTPConnection", side_effect=AssertionError("unexpected connection")):
            for family in ("settlement", "frontend.table", "research.evidence", "qa.python", "workflow.events"):
                events = automatic(submit(fixture(family)), "absent")["events"]
                detail = events[-2]["detail"]
                self.assertEqual((detail["route"], detail["model_calls"]), ("L1", 0))
                self.assertEqual(events[-1]["state"], "HOLD" if family == "research.evidence" else "COMPLETED")
            task = fixture("settlement")
            rates = register(fixture("adjustments"))
            task["input_refs"] = [reference(rates, "receipt")]
            result = automatic(submit(task), "absent")["events"]
            self.assertEqual(result[-1]["detail"]["artifact"], digest(dict(status="OK", total_cents=160, count=2)))
            self.assertEqual(result[-2]["detail"]["asset_lock"]["version"], 1)
            withdraw("rates", 1)
            run = submit(task)
            self.assertEqual(automatic(run, "absent")["events"][-1]["state"], "HOLD")
            self.assertEqual(report(run)["events"][-1]["state"], "HOLD")

    def test_approved_first(self):
        task = fixture("cart")
        source = submit(task)
        execute(source, lambda t: solve(t, supplied=fixture("cart-expression")))
        name = extract(source)["node"]
        verify(name, 1, fixture("cart-validation"))
        change(name, 1, "promote", "test")
        with patch("axi.model.local_model", side_effect=ModelError("unavailable")) as check:
            result = automatic(submit(task), "absent")["events"]
            self.assertEqual(result[-2]["detail"]["selection_reason"], "approved_expression")
            check.assert_not_called()
            change(name, 1, "revoke", "test")
            run = submit(task)
            held = automatic(run, "absent")["events"][-1]
            self.assertEqual(held["state"], "HOLD")
            self.assertEqual(held["detail"]["reason"], "fallback_unavailable")
            self.assertNotIn("artifact", held["detail"])
            check.assert_called_once()
            data = json.loads(Path(export_run(run)["file"]).read_bytes())["receipt"]
            self.assertEqual(data["metrics"]["calls"], 0)

    def test_one_call(self):
        task = fixture("cart")
        with patch("axi.model.local_model", return_value={"name":"demo:latest"}), \
                patch("axi.model.http.client.HTTPConnection") as conn:
            reply = conn.return_value.getresponse.return_value
            reply.status = 200
            reply.read.return_value = json.dumps(dict(model="demo:latest", done=True, response=json.dumps(fixture("cart-expression")))).encode()
            result = automatic(submit(task), "demo")["events"]
            self.assertEqual(result[-2]["detail"]["selection_reason"], "new_candidate")
            self.assertEqual(result[-2]["detail"]["assessment"], "unverified")
            self.assertEqual(result[-2]["detail"]["model_calls"], 1)
            self.assertEqual(result[-1]["detail"]["artifact"], digest({"value":130}))
            task["approved_capabilities"] = []
            held = automatic(submit(task), "demo")["events"][-1]
            self.assertEqual(held["detail"]["reason"], "missing_write_grant")
            self.assertEqual(conn.call_count, 1)

    def test_no_model(self):
        held = automatic(submit(fixture("cart")))["events"][-1]
        self.assertEqual(held["state"], "HOLD")
        self.assertEqual(held["detail"]["reason"], "no_approved_expression_or_model")

    def test_paired_public_routes(self):
        import time
        from axi.bench import cases
        from axi.evaluate import grade
        from axi.model import Ollama

        def fixture_transport(payload, timeout):
            case = json.loads(payload["prompt"].split("Input: ", 1)[1])
            key = ["vendor", "receipt"] if case["identity"] == "vendor_receipt" else ["receipt"]
            plan = dict(key=key, duplicate="once", conflict="hold")
            return dict(done=True, response=json.dumps(plan))

        rows = []
        with patch("axi.model.http.client.HTTPConnection", side_effect=AssertionError("network")):
            for index, (split, number, case) in enumerate(cases()):
                task = dict(fixture("settlement"), case=case)
                row = dict(split=split, number=number)
                for mode in (("auto", "fixture") if index % 2 else ("fixture", "auto")):
                    run = submit(task)
                    start = time.perf_counter_ns()
                    if mode == "auto":
                        trace = automatic(run, "absent")["events"]
                    else:
                        model = Ollama("fixture", transport=fixture_transport)
                        trace = execute(run, lambda t: solve(t, model), model)["events"]
                    elapsed = time.perf_counter_ns() - start
                    metrics, last = trace[-2:]
                    calls = metrics["detail"]["model_calls"]
                    self.assertEqual(calls, int(mode == "fixture"))
                    key = last["detail"]["artifact"]
                    result = json.loads((Path(".axi/objects") / key).read_bytes())
                    self.assertTrue(grade(case, result)["correct"])
                    self.assertEqual(last["state"], "HOLD" if result["status"] == "HOLD" else "COMPLETED")
                    row[mode] = [elapsed, calls, key]
                    row["status"] = last["state"]
                self.assertEqual(row["auto"][2], row["fixture"][2])
                rows.append(row)
                print("AUTO_ROUTE", json.dumps(row), flush=True)
        self.assertEqual(len(rows), 40)

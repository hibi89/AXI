from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.__main__ import automatic, solve
from axi.registry import extract, verify, change
from axi.storage import submit, execute, ledger
from axi.task import digest
from axi.transfer import export_run, inspect_export

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


class Pipeline(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(folder.name)
        self.base = json.loads((ROOT / "cart.json").read_bytes())
        self.spec = deepcopy(self.base)
        self.spec["family"] = "backend.pipeline"
        self.spec["objective"] = self.spec["requirements"][0]["text"] = "Combine goods and delivery."
        self.spec["evaluator_version"] = self.spec["requirements"][0]["acceptance_ref"] = "pipeline.v1"
        self.spec["constraints"]["budget"] = 3
        self.spec["case"] = dict(inputs=dict(prices=[10, 20], distance=4), steps={})
        self.steps = self.spec["case"]["steps"]
        self.goods = self.add("goods", "Sum goods", "sum(prices)", {"prices":"input.prices"},
                              [[{"prices":[n]}, n] for n in range(4)])
        self.fee = self.add("fee", "Double distance", "distance*2", {"distance":"input.distance"},
                            [[{"distance":n}, 2*n] for n in range(4)])
        self.add("finish", "Add goods and fee", "goods+fee", {"goods":"step.goods", "fee":"step.fee"},
                 [[{"goods":n, "fee":1}, n+1] for n in range(4)])

    def add(self, name, title, expression, edges, cases):
        task = deepcopy(self.base)
        task["requirements"][0]["text"] = task["objective"] = title
        task["case"] = cases[0][0]
        src = submit(task)
        execute(src, lambda t: solve(t, supplied=dict(expression=expression)))
        body = extract(src)
        node, v = body["node"], body["version"]
        verify(node, v, cases[1:])
        change(node, v, "promote", "test")
        self.steps[name] = dict(node=node, version=v, sha256=digest(body), args=edges)
        return node

    def check_run(self, expected, reused):
        run = submit(self.spec)
        with patch("axi.model.local_model", side_effect=AssertionError("model")):
            events = automatic(run, "unused")["events"]
        self.assertEqual(events[-1]["state"], "COMPLETED")
        self.assertEqual(events[-1]["detail"]["artifact"], digest({"value": expected}))
        info = events[-2]["detail"]
        self.assertNotIn("_pipeline_values", info)
        self.assertEqual(info["model_calls"], 0)
        self.assertEqual({s["name"] for s in info["steps"] if s["reused_run"]}, reused)
        return run

    def test_join(self):
        self.check_run(38, set())
        with patch("axi.expression.Program.run", side_effect=AssertionError("recomputed")):
            self.check_run(38, set(self.steps))
        self.spec["case"]["inputs"]["distance"] = 7
        self.check_run(44, {"goods"})
        self.spec["case"]["inputs"]["prices"] = [15, 15]
        run = self.check_run(44, {"fee", "finish"})
        exported = Path(export_run(run)["file"])
        self.assertEqual(inspect_export(exported, self.spec)["status"], "REFERENCES_MATCH")
        change(self.fee, 1, "revoke", "test")
        self.assertEqual(inspect_export(exported, self.spec)["status"], "HOLD")
        self.assertEqual(automatic(submit(self.spec))["events"][-1]["state"], "HOLD")

    def test_version(self):
        self.check_run(38, set())
        old = deepcopy(self.spec)
        self.add("fee", "Double distance", "distance+distance", {"distance":"input.distance"},
                 [[{"distance":n}, 2*n] for n in range(4)])
        self.assertEqual(automatic(submit(old))["events"][-1]["state"], "HOLD")
        self.check_run(38, {"goods"})
        self.spec["constraints"]["budget"] = 4
        self.check_run(38, set())

    def test_invalid(self):
        for bad in ("step.finish", "step.missing", "input.unknown"):
            task = deepcopy(self.spec)
            task["case"]["steps"]["goods"]["args"]["prices"] = bad
            with self.assertRaises(ValueError):
                submit(task)
        self.spec["constraints"]["budget"] = 2
        with self.assertRaises(ValueError):
            submit(self.spec)
        self.spec["constraints"]["budget"] = 3
        self.steps["goods"]["sha256"] = "0"*64
        self.assertEqual(automatic(submit(self.spec))["events"][-1]["state"], "HOLD")

    def test_commit_guard(self):
        from axi.graph import run_pipeline
        def race(*args):
            result = run_pipeline(*args)
            change(self.goods, 1, "revoke", "concurrent")
            return result
        run = submit(self.spec)
        with patch("axi.graph.run_pipeline", race):
            self.assertEqual(automatic(run)["events"][-1]["state"], "HOLD")
        self.assertFalse((Path(".axi/workspaces") / run / "out/result.json").exists())
        with ledger() as db:
            self.assertFalse(db.execute("SELECT 1 FROM pipeline_values WHERE run=?", (run,)).fetchone())

    def test_corruption(self):
        run = self.check_run(38, set())
        with ledger() as db:
            db.execute("UPDATE pipeline_values SET value='999' WHERE run=? AND name='goods'", (run,))
        with self.assertRaisesRegex(ValueError, "cache mismatch"):
            automatic(submit(self.spec))

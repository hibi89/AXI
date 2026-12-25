import json
import os
import sqlite3
import tempfile
import time
import unittest
from argparse import Namespace
from datetime import date
from pathlib import Path
from unittest.mock import patch

from axi import assets
from axi.__main__ import solve
from axi.node import operate, write_package
from axi.registry import extract, verify, change
from axi.storage import execute, ledger, report, submit
from axi.task import digest

FIX = Path(__file__).resolve().parents[1] / "fixtures"


class Assets(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)
        self.task = json.loads((FIX / "settlement.json").read_bytes())
        self.data = json.loads((FIX / "adjustments.json").read_bytes())
        self.first = assets.register(self.data)
        self.task["input_refs"] = [assets.reference(self.first, "receipt")]

    def run_case(self, package=None):
        run = submit(self.task)
        start = time.perf_counter_ns()
        if package:
            trace = operate(Namespace(file=package, op="run", run_id=run))
        else:
            trace = execute(run, solve)
        elapsed = time.perf_counter_ns() - start
        final = trace["events"][-1]
        self.assertEqual(final["state"], "COMPLETED")
        output = json.loads((Path(".axi/objects") / final["detail"]["artifact"]).read_bytes())
        return run, output, trace["events"][-2]["detail"], elapsed

    def test_cross(self):
        run, old, _, _ = self.run_case()
        name = extract(run)["node"]
        verify(name, 1)
        change(name, 1, "promote", "comparison")
        path = Path(write_package(name)["file"])
        second = assets.register(dict(self.data, values={"shop": -7}))
        self.assertEqual([m["version"] for m in assets.catalog()], [1, 2])
        for meta, total in [(self.first, 160), (second, 136)]:
            self.task["input_refs"] = [assets.reference(meta, "receipt")]
            for package in (None, path):
                run, output, metrics, elapsed = self.run_case(package)
                self.assertEqual(output, {"status": "OK", "count": 2, "total_cents": total})
                self.assertEqual(metrics["asset_lock"]["version"], meta["version"])
                self.assertEqual(metrics["route"], "AXNODE" if package else "L2")
                print("ASSET_CROSS", json.dumps(dict(run=run, version=meta["version"], total=total,
                      route=metrics["route"], input=digest(self.task["case"]), elapsed_ns=elapsed)))
        self.task["input_refs"] = [assets.reference(self.first, "receipt")]
        self.assertEqual(self.run_case(path)[1], old)

    def test_selected_only(self):
        other = assets.reference(self.first, "vendor_receipt")
        other["path"] = "assets/vendor_receipt/unavailable/999"
        self.task["input_refs"].append(other)
        self.assertEqual(self.run_case()[1]["total_cents"], 160)
        self.task["case"]["identity"] = "vendor_receipt"
        run = submit(self.task)
        with self.assertRaises(PermissionError):
            execute(run, solve)
        self.assertEqual(report(run)["events"][-1]["state"], "HOLD")

    def test_revoke_before_commit(self):
        run = submit(self.task)
        def interrupt(task):
            result = solve(task)
            assets.withdraw("rates", 1)
            return result
        with self.assertRaises(PermissionError):
            execute(run, interrupt)
        self.assertFalse((Path(".axi/workspaces") / run / "out/result.json").exists())
        with self.assertRaises(PermissionError):
            self.run_case()

    def test_expiry_and_digest(self):
        with patch("axi.assets.today", return_value=date(2100, 1, 1)), self.assertRaises(PermissionError):
            self.run_case()
        with ledger() as db, self.assertRaises(sqlite3.IntegrityError):
            db.execute("DELETE FROM payloads")
        self.task["input_refs"][0]["sha256"] = "a" * 64
        with self.assertRaises(ValueError):
            self.run_case()
        self.task["input_refs"][0]["path"] = "assets/receipt/rates/latest"
        with self.assertRaises(ValueError):
            submit(self.task)

    def test_version_matrix(self):
        from axi.bench import cases
        from axi.backend import compile_plan
        from axi.evaluate import expected
        from axi.graph import evaluate
        import random
        seed = self.run_case()[0]
        name = "settlement.receipt"
        second = assets.register(dict(self.data, values={"shop": -7}))
        packages = {}
        for index, strategy in enumerate(("split.v1", "compact.v2"), 1):
            for _, _, case in cases():
                self.assertEqual(evaluate(case, compile_plan(case), strategy), expected(case))
            body = extract(seed, strategy)
            self.assertEqual(body["version"], index)
            self.assertTrue(all(verify(name, index)["checks"]))
            change(name, index, "promote", "matrix test")
            packages[index] = Path(write_package(name)["file"])
        rng = random.Random(42)
        order = [(v, d) for v in (1, 2) for d in (1, 2)] * 3
        rng.shuffle(order)
        active = 2
        for version, dataset in order:
            if active != version:
                change(name, version, "rollback", "matrix test")
                active = version
            meta = (self.first, second)[dataset - 1]
            self.task["input_refs"] = [assets.reference(meta, "receipt")]
            run, output, metrics, elapsed = self.run_case(packages[version])
            self.assertEqual(output["total_cents"], (160, 136)[dataset - 1])
            self.assertEqual(metrics["lock"]["version"], version)
            self.assertEqual(metrics["asset_lock"]["version"], dataset)
            self.assertEqual(len(metrics["steps"]), (5, 3)[version - 1])
            print("MATRIX_ROW", json.dumps(dict(run=run, node=version, asset=dataset,
                  ns=elapsed, output=output, selected_steps=len(metrics["steps"]),
                  binary=metrics["lock"]["binary_sha256"],
                  metadata=metrics["asset_lock"]["metadata_sha256"])))
        with self.assertRaises(ValueError):
            self.run_case(packages[3 - active])
        change(name, active, "revoke", "end")
        with self.assertRaises(PermissionError):
            self.run_case(packages[active])

    def test_cli_asset_binding(self):
        import subprocess
        import sys
        def cli(*args):
            return json.loads(subprocess.check_output([sys.executable, "-I", "-m", "axi", *args]))
        second = cli("asset", "register", FIX / "adjustments.json")
        self.assertEqual(second["version"], 2)
        run = cli("task", "submit", "--spec", FIX / "settlement.json", "--asset", "rates", "1")["run_id"]
        receipt = cli("run", run)
        self.assertEqual(receipt["events"][-2]["detail"]["asset_lock"]["version"], 1)
        self.assertEqual(cli("audit")["status"], "CLEAN")
        cli("asset", "revoke", "rates", "1")
        self.assertIsNotNone(cli("asset", "list")[0]["revoked_at"])

    def test_change_impact(self):
        run = self.run_case()[0]
        name = extract(run)["node"]
        verify(name, 1)
        change(name, 1, "promote", "test")
        path = Path(write_package(name)["file"])
        def check(total, expected):
            run, value, metrics, ns = self.run_case(path)
            self.assertEqual(value["total_cents"], total)
            reused = [s["name"] for s in metrics["steps"] if s["reused_run"]]
            self.assertEqual(reused, expected)
            print("DEPENDENCY", json.dumps(dict(total=total, reused=reused, ns=ns)))
            self.assertTrue((Path(".axi/workspaces") / run / "out/result.json").is_file())
        check(160, [])
        check(160, ["key", "single", "total", "count", "finish"])
        other = assets.register(dict(self.data, values={"shop": -7}))
        self.task["input_refs"] = [assets.reference(other, "receipt")]
        check(136, ["key", "count"])
        self.task["environment_fingerprint"] = "other"
        check(136, [])
        with ledger() as db:
            db.execute("UPDATE dependency_keys SET binding='bad' WHERE name='key'")
        with self.assertRaisesRegex(ValueError, "checkpoint key corruption"):
            self.run_case(path)

    def test_no_cache_from_failed_task(self):
        run = self.run_case()[0]
        name = extract(run)["node"]
        verify(name, 1)
        change(name, 1, "promote", "test")
        path = Path(write_package(name)["file"])
        with patch("axi.storage.Broker.execute", side_effect=PermissionError()), self.assertRaises(PermissionError):
            self.run_case(path)
        metrics = self.run_case(path)[2]
        self.assertFalse(any(s["reused_run"] for s in metrics["steps"]))

    def test_database_lifetime(self):
        import random
        from axi import graph
        run = self.run_case()[0]
        name = extract(run)["node"]
        verify(name, 1)
        change(name, 1, "promote", "checkpoint experiment")
        path = Path(write_package(name)["file"])
        self.run_case(path)
        rng = random.Random(610)
        for pair in range(7):
            modes = ["reuse", "reopen"]
            rng.shuffle(modes)
            for mode in modes:
                transaction = graph.checkpoint if mode == "reuse" else lambda _: ledger()
                with patch.object(graph, "checkpoint", transaction):
                    _, result, info, ns = self.run_case(path)
                self.assertEqual(result["total_cents"], 160)
                self.assertEqual(sum(bool(s["reused_run"]) for s in info["steps"]), 5)
                print("DB_LIFETIME", json.dumps(dict(pair=pair, mode=mode, ns=ns)))

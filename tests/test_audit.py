import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from axi.assets import reference, register, withdraw
from axi.audit import inspect_store
from axi.backend import solve_settlement
from axi.node import Container, pack, write_package
from axi.registry import change, extract, search, verify
from axi.storage import execute, submit
from axi.task import canonical, parse

FIX = Path(__file__).resolve().parents[1] / "fixtures"


class Audit(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)
        self.spec = parse((FIX / "settlement.json").read_bytes())
        self.asset = register(parse((FIX / "adjustments.json").read_bytes()))
        self.spec["input_refs"] = [reference(self.asset, "receipt")]
        self.run_id = submit(self.spec)
        execute(self.run_id, solve_settlement)
        self.node = extract(self.run_id)["node"]

    def approve(self):
        verify(self.node, 1)
        change(self.node, 1, "promote", "audit fixtures")
        return Path(write_package(self.node)["file"])

    def check(self, expected):
        before = search("")
        result = inspect_store()
        self.assertEqual(search(""), before)
        observed = sorted(x["code"] for x in result["issues"])
        self.assertEqual(observed, sorted(expected))
        self.assertEqual(result["status"], "HOLD" if expected else "CLEAN")
        print("AUDIT_ORACLE", json.dumps({"expected": expected, "observed": observed}))

    def test_no_self_promotion(self):
        self.check(["unverified"])
        self.assertEqual(search("")[0]["status"], "draft")
        self.approve()
        self.check([])
        with patch("axi.audit.today", return_value=date(2100, 1, 1)):
            self.check(["expired"])
        withdraw("rates", 1)
        self.check(["revoked_dependency"])

    def test_cycle(self):
        path = self.approve()
        blob = Container(path.read_bytes())
        control = parse(blob.load("control", 1))
        control["graph"][0][2] = ["finish"]
        path.write_bytes(pack([("control", 1, canonical(control).encode()),
                               ("rules", 3, blob.load("rules", 3))]))
        self.check(["invalid_graph"])

    def test_refs(self):
        self.approve()
        ref = self.spec["input_refs"][0]
        ref["sha256"] = "d" * 64
        submit(self.spec)
        ref["path"] = "assets/receipt/missing/1"
        submit(self.spec)
        self.check(["version_conflict", "broken_reference"])

    def test_corrupt_file(self):
        path = self.approve()
        path.write_bytes(path.read_bytes()[:-1])
        self.check(["package_invalid"])

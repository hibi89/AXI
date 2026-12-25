import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from axi import registry as reg
from axi.backend import solve_settlement
from axi.storage import execute, submit

SPEC = Path(__file__).resolve().parents[1] / "fixtures" / "settlement.json"


class Experiences(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.task = json.loads(SPEC.read_bytes())
        self.node = "settlement.receipt"

    def draft(self):
        run = submit(self.task)
        execute(run, solve_settlement)
        return reg.extract(run)

    def promote(self):
        draft = self.draft()
        version = draft["version"]
        reg.verify(self.node, version)
        reg.change(self.node, version, "promote", "fixture approval")

    def test_reuse(self):
        self.task["case"]["rows"][0]["vendor"] = "sensitive-label"
        self.promote()
        self.assertNotIn("sensitive-label", json.dumps(reg.search("")))
        self.task["case"]["rows"][2]["cents"] = 75
        value, metrics = solve_settlement(self.task)
        self.assertEqual(metrics["route"], "L2")
        self.assertEqual(value["total_cents"], 175)
        self.task["case"]["identity"] = "vendor_receipt"
        self.assertEqual(solve_settlement(self.task)[1]["route"], "L1")
        self.draft()
        self.assertEqual(len(reg.search("백엔드.axnode")), 2)

    def test_lifecycle(self):
        self.draft()
        with self.assertRaises(ValueError):
            reg.change(self.node, 1, "promote", "reject")
        reg.verify(self.node, 1)
        reg.change(self.node, 1, "promote", "first")
        self.promote()
        reg.change(self.node, 1, "rollback", "restore")
        self.assertEqual(reg.route(self.task)["version"], 1)
        reg.change(self.node, 1, "revoke", "withdraw")
        self.assertIsNone(reg.route(self.task))
        with self.assertRaises(ValueError):
            reg.change(self.node, 1, "rollback", "forbidden")

    def test_interrupted_switch(self):
        self.promote()
        self.draft()
        reg.verify(self.node, 2)
        original = reg.event
        def crash(db, node, version, action, evidence):
            if action == "promoted":
                raise RuntimeError("injected")
            original(db, node, version, action, evidence)
        with patch.object(reg, "event", crash), self.assertRaises(RuntimeError):
            reg.change(self.node, 2, "promote", "test")
        self.assertEqual(reg.route(self.task)["version"], 1)
        self.assertEqual([r["status"] for r in reg.search("")], ["promoted", "validated"])

import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from argparse import Namespace
from contextlib import chdir, closing
from pathlib import Path
from unittest.mock import patch

from axi.backend import solve_settlement
from axi.node import operate, preflight, write_package
from axi.registry import extract, verify, change
from axi.storage import submit, execute, report, snapshot_create, snapshot_check
from axi.transform import run as transform

FIXTURES = Path(__file__).resolve().parents[1]/"fixtures"


def fixture(name):
    return json.loads((FIXTURES/(name+".json")).read_bytes())


class NodeCheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.origin = Path.cwd()
        self.spec = fixture("settlement")
        self.run = submit(self.spec)
        self.original = execute(self.run, solve_settlement)
        self.node = extract(self.run)["node"]
        verify(self.node, 1)
        change(self.node, 1, "promote", "synthetic")
        self.path = Path(write_package(self.node)["file"]).resolve()
        self.side = self.path.with_name(self.path.name+".axi.json")

    def test_no_effects(self):
        pending = submit(self.spec)
        before = report(pending)
        with patch("axi.model.http.client.HTTPConnection") as http, patch("axi.graph.run_graph") as graph:
            data = preflight(self.path)
            self.assertEqual((data["status"], data["version"]), ("MATCH",1))
            self.assertEqual(data["profile"], "axi-settlement-v1")
            self.assertEqual(data["model_calls"], 0)
            self.assertNotIn(self.node, str(data))
            self.assertNotIn(str(self.origin), str(data))
            http.assert_not_called()
            graph.assert_not_called()
        self.assertEqual(report(pending), before)
        self.assertEqual(report(self.run), self.original)
        change(self.node, 1, "revoke", "withdraw")
        self.assertEqual(preflight(self.path)["reason"], "inactive_version")
        with self.assertRaises(PermissionError):
            operate(Namespace(op="run", file=self.path, run_id=pending))
        self.assertEqual(report(pending)["events"][-1]["state"], "HOLD")

    def test_mismatch(self):
        self.assertEqual(preflight(self.path)["status"], "MATCH")
        meta = json.loads(self.side.read_bytes())
        self.side.unlink()
        self.assertEqual(preflight(self.path)["reason"], "missing_metadata")
        for data, reason in [(None, "invalid_metadata"), (dict(meta, version=True), "invalid_metadata"),
                             (dict(meta, version=2), "missing_version"),
                             (dict(meta, binary_sha256="0"*64), "envelope_mismatch"),
                             (dict(meta, effect="private"), "package_mismatch")]:
            self.side.write_text(json.dumps(data), encoding="utf8")
            self.assertEqual(preflight(self.path)["reason"], reason)
        pending = submit(self.spec)
        with self.assertRaises(ValueError):
            operate(Namespace(op="run", file=self.path, run_id=pending))
        self.assertEqual(report(pending)["events"][-1]["state"], "FAILED")
        self.path.write_bytes(self.path.read_bytes()[:-1])
        self.assertEqual(preflight(self.path)["reason"], "invalid_envelope")

    def test_moved(self):
        dest = self.origin/"empty"
        dest.mkdir()
        with chdir(dest):
            self.assertEqual(preflight(self.path)["reason"], "missing_workspace")
            self.assertFalse(Path(".axi").exists())
            shutil.copytree(self.origin/".axi", ".axi")
            self.assertEqual(preflight(self.path)["reason"], "workspace_moved")

    def test_history(self):
        with closing(sqlite3.connect(".axi/store.sqlite")) as db:
            db.execute("INSERT INTO changes(node,version,action,evidence) VALUES(?,1,'promoted','{}')", (self.node,))
            db.commit()
        self.assertEqual(preflight(self.path)["reason"], "approval_unavailable")
        with self.assertRaises(ValueError):
            operate(Namespace(op="run", file=self.path, run_id=submit(self.spec)))

    def test_rollback(self):
        extract(self.run, strategy="compact.v2")
        verify(self.node, 2)
        change(self.node, 2, "promote", "switch")
        self.assertEqual(preflight(self.path)["reason"], "inactive_version")
        change(self.node, 1, "rollback", "restore")
        self.assertEqual(preflight(self.path)["status"], "MATCH")

    def test_transform_restore(self):
        task = fixture("cart")
        source = submit(task)
        initial = execute(source, lambda t: transform(t, supplied=fixture("cart-expression")))
        node = extract(source)["node"]
        verify(node, 1, fixture("cart-validation"))
        change(node, 1, "promote", "cart")
        pair = Path(write_package(node)["file"])
        self.assertEqual(preflight(pair)["profile"], "axi-transform-v1")
        data = snapshot_create()
        dest = self.origin/"new"
        dest.mkdir()
        with chdir(dest):
            snapshot_check(self.origin/data["folder"], data["evidence"], data["authority"], restore=True)
            self.assertEqual(preflight(pair)["status"], "MATCH")
            result = operate(Namespace(op="run", file=pair, run_id=submit(task)))
            self.assertEqual(result["events"][-1]["detail"]["artifact"], initial["events"][-1]["detail"]["artifact"])

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_window(self):
        from axi.ui import Desk, tk
        from desktop_support import desktop_window
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        self.assertEqual(desk.transfer_menu.entrycget(6, "label"), "AXNODE 승인 대조")
        with patch("axi.ui.filedialog.askopenfilename", return_value=str(self.path)):
            desk.transfer_menu.invoke("AXNODE 승인 대조")
            self.assertEqual(json.loads(desk.view.get("1.0","end"))["status"], "MATCH")
            change(self.node, 1, "revoke", "withdraw")
            desk.transfer_menu.invoke("AXNODE 승인 대조")
            self.assertEqual(json.loads(desk.view.get("1.0","end"))["reason"], "inactive_version")

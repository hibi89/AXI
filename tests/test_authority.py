import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from axi.assets import register, withdraw
from axi.backend import solve_settlement
from axi.diagnostic import synthetic
from axi.registry import change, extract, verify
from axi.storage import RestoreHold, execute, submit, report, workspace_authority


class WorkspaceAuthority(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        self.root = Path(tmp.name).resolve()
        self.first = self.root / "first"
        self.first.mkdir()
        os.chdir(self.first)
        self.run_id = submit(synthetic())
        self.original = execute(self.run_id, solve_settlement)
        self.node = extract(self.run_id)["node"]
        verify(self.node, 1)
        change(self.node, 1, "promote", "test")
        spec = Path(__file__).resolve().parents[1] / "fixtures" / "adjustments.json"
        self.asset = register(json.loads(spec.read_bytes()))
        self.key = workspace_authority()["authority"]
        self.copy = self.root / "copy"
        shutil.copytree(self.first, self.copy)

    def cli(self, *args, code=0):
        proc = subprocess.run([sys.executable, "-I", "-m", "axi", *args],
                              capture_output=True, timeout=25)
        self.assertEqual(proc.returncode, code, proc.stderr[-200:])
        return json.loads(proc.stdout) if proc.stdout else None

    def test_explicit_transfer(self):
        self.assertEqual(self.cli("authority")["authority"], self.key)
        os.chdir(self.copy)
        self.assertEqual(self.cli("authority", code=3)["reason"], "workspace_moved")
        audit = self.cli("audit", code=3)
        self.assertEqual(audit["issues"][0]["code"], "workspace_moved")
        self.cli("restore", "--authority", self.key, code=2)
        self.cli("restore", "--authority", "0"*64, "--approve", code=3)
        self.cli("authority", "--enroll-existing", code=3)
        with self.assertRaises(RestoreHold):
            submit(synthetic())
        receipt = self.cli("restore", "--authority", self.key, "--approve")
        self.assertEqual(receipt["generation"], 2)
        self.assertNotEqual(receipt["authority"], self.key)
        self.assertEqual(report(self.run_id), self.original)
        use = execute(submit(synthetic()), solve_settlement)
        self.assertEqual(use["events"][-2]["detail"]["route"], "L2")
        second = self.root / "second"
        shutil.copytree(self.copy, second)
        os.chdir(second)
        with self.assertRaises(RestoreHold):
            workspace_authority(expected=self.key)
        self.assertEqual(workspace_authority(expected=receipt["authority"])["generation"], 3)

    def test_node_revoked(self):
        change(self.node, 1, "revoke", "test")
        self.deny_latest()

    def test_data_withdrawn(self):
        withdraw(self.asset["asset_id"], 1)
        self.deny_latest()

    def deny_latest(self):
        latest = workspace_authority()["authority"]
        self.assertNotEqual(latest, self.key)
        os.chdir(self.copy)
        with self.assertRaisesRegex(RestoreHold, "authority_mismatch"):
            workspace_authority(expected=latest)
        with self.assertRaises(RestoreHold):
            report(self.run_id)

    def test_legacy(self):
        db = sqlite3.connect(".axi/store.sqlite")
        db.execute("DROP TABLE workspace_bindings")
        db.close()
        with self.assertRaisesRegex(RestoreHold, "legacy"):
            report(self.run_id)
        self.assertEqual(workspace_authority(enroll=True)["generation"], 1)
        self.assertEqual(report(self.run_id), self.original)

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_restore_menu(self):
        from unittest.mock import patch
        from axi.ui import Desk, tk
        os.chdir(self.copy)
        from desktop_support import desktop_window
        window = desktop_window(self, tk)
        desk = Desk(window)
        self.assertIn("복원", desk.status.get())
        self.assertEqual(desk.transfer_menu.entrycget(1,"label"),"사본 복원 승인")
        with patch("axi.ui.simpledialog.askstring", return_value=self.key), \
                patch("axi.ui.messagebox.askyesno", return_value=False):
            desk.transfer_menu.invoke("사본 복원 승인")
        self.assertFalse(desk.queue.get_children())
        with patch("axi.ui.simpledialog.askstring", return_value="0"*64), \
                patch("axi.ui.messagebox.askyesno", return_value=True):
            desk.transfer_menu.invoke("사본 복원 승인")
        self.assertIn("일치하지", desk.status.get())
        with patch("axi.ui.simpledialog.askstring", return_value=self.key), \
                patch("axi.ui.messagebox.askyesno", return_value=True):
            desk.transfer_menu.invoke("사본 복원 승인")
        self.assertIn(self.run_id, desk.queue.get_children())
        desk.transfer_menu.invoke("권한 확인값 표시")
        self.assertIn(workspace_authority()["authority"], desk.view.get("1.0", "end"))

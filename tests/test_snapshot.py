import contextlib
import io
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from axi.__main__ import main
from axi.registry import extract, verify, change
from axi.storage import (RestoreHold, report, departure_check, snapshot_create, snapshot_check, submit,
                         workspace_authority, execute)
from axi.backend import solve_settlement

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


class Snapshots(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.source = Path.cwd()
        self.target = self.source / "target"
        self.target.mkdir()
        self.spec = json.loads((ROOT / "settlement.json").read_bytes())
        self.run = submit(self.spec)
        self.result = execute(self.run, solve_settlement)
        self.name = extract(self.run)["node"]
        verify(self.name, 1)
        change(self.name, 1, "promote", "synthetic")

    def make(self):
        proof = snapshot_create()
        return self.source/proof["folder"], proof["evidence"], proof["authority"]

    def test_departure_receipt(self):
        _, evidence, authority = self.make()
        folders = set(Path.cwd().iterdir())
        for _ in range(2):
            self.assertEqual(departure_check(evidence, authority)["status"], "UNCHANGED")
        with self.assertRaisesRegex(RestoreHold, "departure_contents_mismatch"):
            departure_check("0"*64, authority)
        with self.assertRaisesRegex(RestoreHold, "departure_authority_mismatch"):
            departure_check(evidence, "0"*64)
        self.assertEqual(folders, set(Path.cwd().iterdir()))
        change(self.name, 1, "revoke", "synthetic")
        with self.assertRaisesRegex(RestoreHold, "departure_authority_mismatch"):
            departure_check(evidence, authority)

    def test_departure_wal(self):
        with contextlib.closing(sqlite3.connect(".axi/store.sqlite")) as reader:
            reader.execute("BEGIN")
            reader.execute("SELECT count(*) FROM tasks").fetchone()
            _, evidence, authority = self.make()
            self.assertEqual(departure_check(evidence, authority)["status"], "UNCHANGED")
            submit(self.spec)
            self.assertGreater(Path(".axi/store.sqlite-wal").stat().st_size, 0)
            self.assertEqual(workspace_authority()["authority"], authority)
            with self.assertRaisesRegex(RestoreHold, "departure_contents_mismatch"):
                departure_check(evidence, authority)

    def test_departure_file(self):
        extra = Path(".axi/note.txt")
        extra.write_bytes(b"before")
        _, evidence, authority = self.make()
        extra.write_bytes(b"during")
        with self.assertRaisesRegex(RestoreHold, "departure_contents_mismatch"):
            departure_check(evidence, authority)
        extra.unlink()
        with self.assertRaisesRegex(RestoreHold, "departure_contents_mismatch"):
            departure_check(evidence, authority)
        with patch("axi.storage._verify_db", side_effect=ValueError("stop")):
            with self.assertRaisesRegex(ValueError, "stop"):
                departure_check(evidence, authority)
        self.assertFalse(list(Path(".").glob("AXI-compare-*")))

    def test_wal_copy(self):
        with contextlib.closing(sqlite3.connect(".axi/store.sqlite")) as reader:
            reader.execute("BEGIN")
            reader.execute("SELECT count(*) FROM tasks").fetchone()
            pending = submit(self.spec)
            self.assertGreater(Path(".axi/store.sqlite-wal").stat().st_size, 0)
            folder, receipt, authority = self.make()
        self.assertFalse((folder / "data/store.sqlite-wal").exists())
        self.assertEqual(report(self.run), self.result)
        with self.assertRaisesRegex(RestoreHold, "workspace_exists"):
            snapshot_check(folder, receipt, authority, restore=True)
        os.chdir(self.target)
        with self.assertRaisesRegex(RestoreHold, "snapshot_inventory_changed"):
            snapshot_check(folder, "0"*64, authority, restore=True)
        self.assertFalse(Path(".axi").exists())
        self.assertEqual(snapshot_check(folder, receipt, authority)["status"], "VERIFIED")
        bound = snapshot_check(folder, receipt, authority, restore=True)
        self.assertEqual(bound["status"], "BOUND")
        self.assertNotEqual(bound["authority"], authority)
        self.assertEqual(report(self.run), self.result)
        self.assertEqual(report(pending)["events"][-1]["state"], "QUEUED")
        self.assertEqual(execute(pending, solve_settlement)["events"][-1]["state"], "COMPLETED")
        self.assertEqual(snapshot_check(folder, receipt, authority)["status"], "VERIFIED")

    def test_revoked_since_backup(self):
        folder, receipt, old = self.make()
        change(self.name, 1, "revoke", "withdraw")
        latest = workspace_authority()["authority"]
        self.assertNotEqual(latest, old)
        os.chdir(self.target)
        with self.assertRaisesRegex(RestoreHold, "authority_mismatch"):
            snapshot_check(folder, receipt, latest, restore=True)
        self.assertFalse(Path(".axi").exists())

    def test_external_changes(self):
        folder, receipt, authority = self.make()
        os.chdir(self.target)
        data = folder / "data"
        obj = data / "objects" / self.result["events"][-1]["detail"]["artifact"]
        raw = obj.read_bytes()
        for edit in (lambda: obj.write_bytes(b"x"*len(raw)), obj.unlink,
                     lambda: (data / "extra.json").write_bytes(b"{}")):
            edit()
            with self.assertRaisesRegex(RestoreHold, "snapshot_contents_changed"):
                snapshot_check(folder, receipt, authority, restore=True)
            self.assertFalse(Path(".axi").exists())
            obj.write_bytes(raw)
        (data / "extra.json").unlink()
        (folder / "inventory.json").write_bytes(b"{}")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            code = main(["snapshot", "verify", str(folder), "--evidence", receipt, "--authority", authority])
        self.assertEqual(code, 3)
        self.assertEqual(json.loads(output.getvalue())["reason"], "snapshot_inventory_changed")

    def test_hardlink(self):
        first = Path("external.txt")
        first.write_bytes(b"outside")
        os.link(first, ".axi/linked")
        with self.assertRaises(ValueError):
            self.make()
        self.assertEqual(first.read_bytes(), b"outside")
        self.assertFalse(list(Path.cwd().glob("AXI-backup-*/inventory.json")))

    def test_source_changed(self):
        from axi.storage import _tree
        def changed(root, destination=None, workspace=False):
            result = _tree(root, destination, workspace)
            if destination and workspace:
                Path(".axi/changed").write_bytes(b"after copy")
            return result
        with patch("axi.storage._tree", changed), self.assertRaisesRegex(ValueError, "source changed"):
            self.make()
        self.assertFalse(list(Path.cwd().glob("AXI-backup-*/inventory.json")))

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_snapshot_ui(self):
        from axi.ui import Desk, tk, backup_dialog, start
        from desktop_support import desktop_window
        window = desktop_window(self, tk)
        desk = Desk(window)
        self.addCleanup(desk.worker.shutdown)
        with patch("axi.ui.messagebox.askyesno", return_value=True):
            desk.transfer_menu.invoke(3)
        receipt = json.loads(desk.view.get("1.0", "end"))
        folder = str(self.source / receipt["folder"])
        keys = [receipt["evidence"], receipt["authority"]]
        with patch("axi.ui.filedialog.askdirectory", return_value=folder), \
                patch("axi.ui.simpledialog.askstring", side_effect=keys):
            desk.transfer_menu.invoke(4)
        self.assertEqual(json.loads(desk.view.get("1.0", "end"))["status"], "VERIFIED")
        os.chdir(self.target)
        with patch("axi.ui.filedialog.askdirectory", return_value=""):
            self.assertEqual(start(restore=True), 3)
        self.assertFalse(Path(".axi").exists())
        with patch("axi.ui.filedialog.askdirectory", return_value=folder), \
                patch("axi.ui.simpledialog.askstring", side_effect=keys), \
                patch("axi.ui.messagebox.askyesno", return_value=True):
            self.assertEqual(backup_dialog(window, restore=True)["status"], "BOUND")
        self.assertEqual(report(self.run), self.result)

    def test_failed_binding_can_retry(self):
        refs = self.make()
        os.chdir(self.target)
        with patch("axi.storage._verify_db", side_effect=sqlite3.OperationalError("injected")):
            with self.assertRaises(sqlite3.OperationalError):
                snapshot_check(*refs, restore=True)
        self.assertFalse(Path(".axi").exists())
        self.assertFalse(list(Path(".").glob("AXI-staging-*")))
        self.assertEqual(snapshot_check(*refs, restore=True)["authority"], workspace_authority()["authority"])
        self.assertEqual(report(self.run), self.result)

    def test_destination_race(self):
        from axi.storage import _publish_workspace
        refs = self.make()
        os.chdir(self.target)
        def race(stage, root):
            root.mkdir()
            _publish_workspace(stage, root)
        with patch("axi.storage._publish_workspace", race):
            with self.assertRaisesRegex(RestoreHold, "workspace_exists"):
                snapshot_check(*refs, restore=True)
        self.assertEqual(list(Path(".axi").iterdir()), [])
        self.assertFalse(list(Path(".").glob("AXI-staging-*")))
        self.assertEqual(snapshot_check(*refs)["status"], "VERIFIED")

    def test_crash_publication_boundary(self):
        import sys
        import subprocess
        import axi.storage
        folder, evidence, authority = self.make()
        os.chdir(self.target)
        code = """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from axi import storage
publish = storage._publish_workspace
def stop(stage, root):
    if sys.argv[2] == 'after':
        publish(stage, root)
    os._exit(74)
storage._publish_workspace = stop
storage.snapshot_check(Path(sys.argv[3]), sys.argv[4], sys.argv[5], restore=True)
"""
        for point in ("before", "after"):
            child = subprocess.run([sys.executable, "-I", "-c", code,
                                    str(Path(axi.storage.__file__).resolve().parents[1]),
                                    point, str(folder), evidence, authority], timeout=30)
            self.assertEqual(child.returncode, 74)
            self.assertEqual(Path(".axi").exists(), point == "after")
            if point == "before":
                abandoned, = Path(".").glob("AXI-staging-*")
                marker = abandoned / "operator-note"
                marker.write_bytes(b"preserve")
        self.assertEqual(marker.read_bytes(), b"preserve")
        self.assertEqual(report(self.run), self.result)
        self.assertNotEqual(workspace_authority()["authority"], authority)
        with self.assertRaisesRegex(RestoreHold, "workspace_exists"):
            snapshot_check(folder, evidence, authority, restore=True)
        print("SNAPSHOT_CRASH", json.dumps(dict(exit=74, before="absent", after="readable",
              retained=True, generation=workspace_authority()["generation"])), flush=True)

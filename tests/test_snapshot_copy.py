import json
import os
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from axi import storage
from axi.storage import RestoreHold, snapshot_check, snapshot_copy, snapshot_create, submit
from test_carry_recovery import hashes


class Copy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.dest = Path("이동 매체")
        self.dest.mkdir()
        fixture = Path(__file__).resolve().parents[1]/"fixtures"/"settlement.json"
        submit(json.loads(fixture.read_bytes()))
        self.info = snapshot_create()
        self.src = Path(self.info["folder"])
        self.keys = self.info["evidence"], self.info["authority"]
        self.before = hashes(self.src)

    def copy(self):
        return snapshot_copy(self.src, self.dest, *self.keys)

    def test_repeated(self):
        one, two = self.copy(), self.copy()
        self.assertNotEqual(one["folder"], two["folder"])
        for row in (one, two):
            folder = self.dest / row["folder"]
            self.assertEqual(hashes(folder), self.before)
            self.assertEqual(snapshot_check(folder, *self.keys)["status"], "VERIFIED")
            self.assertEqual(row["bytes"], sum(x.stat().st_size for x in folder.rglob("*") if x.is_file()))
            with self.assertRaises(RestoreHold):
                snapshot_copy(self.src, folder/"data", *self.keys)
            self.assertEqual(hashes(folder), self.before)
        self.assertEqual(self.before, hashes(self.src))

    def test_preflight(self):
        for target in (self.src, self.src/"data", Path(".axi")):
            with self.assertRaises(RestoreHold):
                snapshot_copy(self.src, target, *self.keys)
        for proof, auth in (("0"*64, self.keys[1]), (self.keys[0], "0"*64)):
            with self.assertRaises(RestoreHold):
                snapshot_copy(self.src, self.dest, proof, auth)
        with patch("shutil.disk_usage", return_value=SimpleNamespace(free=0)):
            with self.assertRaisesRegex(RestoreHold, "insufficient_space"):
                self.copy()
        (self.src/"data/extra.txt").write_bytes(b"new")
        with self.assertRaisesRegex(RestoreHold, "snapshot_contents_changed"):
            self.copy()
        self.assertFalse(list(self.dest.iterdir()))

    @unittest.skipIf(os.name == "nt", "symlink creation privileges vary")
    def test_link(self):
        Path("alias").symlink_to(self.dest, target_is_directory=True)
        with self.assertRaises(ValueError):
            snapshot_copy(self.src, Path("alias"), *self.keys)
        self.assertFalse(list(self.dest.iterdir()))

    def test_failure(self):
        real = storage._copy_checked
        def fault(path, target=None):
            if target is not None:
                target.write_bytes(b"part")
                raise OSError("write interrupted")
            return real(path)
        with patch("axi.storage._copy_checked", side_effect=fault):
            with self.assertRaises(OSError):
                self.copy()
        stage, = self.dest.iterdir()
        self.assertTrue(stage.name.startswith("AXI-copying-"))
        with self.assertRaisesRegex(RestoreHold, "incomplete_transfer"):
            snapshot_check(stage, *self.keys)
        with self.assertRaises(RestoreHold):
            snapshot_copy(stage, self.dest, *self.keys)
        self.assertEqual(self.before, hashes(self.src))
        self.assertEqual(self.copy()["status"], "COPIED")

    def test_race(self):
        publish = storage._publish_workspace
        def race(stage, final):
            final.mkdir()
            (final/"keep").write_bytes(b"safe")
            publish(stage, final)
        with patch("axi.storage._publish_workspace", side_effect=race):
            with self.assertRaises((RestoreHold, OSError)):
                self.copy()
        final, = self.dest.glob("AXI-backup-*")
        self.assertEqual((final/"keep").read_bytes(), b"safe")
        self.assertEqual(len(hashes(final)), 1)
        stage, = self.dest.glob("AXI-copying-*")
        self.assertEqual(hashes(stage), self.before)
        with self.assertRaisesRegex(RestoreHold, "incomplete_transfer"):
            snapshot_check(stage, *self.keys)
        self.assertEqual(self.before, hashes(self.src))

    def test_change_during_copy(self):
        real = storage._copy_checked
        def change(path, target=None):
            result = real(path, target)
            if target and path.name == "inventory.json":
                (self.src/"data/extra.txt").write_bytes(b"change")
            return result
        with patch("axi.storage._copy_checked", side_effect=change):
            with self.assertRaisesRegex(RestoreHold, "snapshot_contents_changed"):
                self.copy()
        self.assertFalse(list(self.dest.glob("AXI-backup-*")))

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_window(self):
        from axi.ui import Desk, tk
        from desktop_support import desktop_window
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        for accept in (False, True):
            with patch("axi.ui.filedialog.askdirectory", side_effect=[str(self.src), str(self.dest)]), \
                    patch("axi.ui.simpledialog.askstring", side_effect=self.keys), \
                    patch("axi.ui.messagebox.askyesno", return_value=accept), \
                    patch.object(desk.window, "after"):
                desk.transfer_menu.invoke(5)
                if not accept:
                    self.assertIsNone(desk.pending)
                    self.assertFalse(list(self.dest.iterdir()))
                else:
                    desk.pending.result(timeout=10)
                    desk.copy_poll()
                    self.assertIsNone(desk.pending)
                    data = json.loads(desk.view.get("1.0", "end"))
                    self.assertEqual(data["status"], "COPIED")
                    self.assertEqual(hashes(self.dest/data["folder"]), self.before)

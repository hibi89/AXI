"""Verify that parallel preflight still refuses every unsafe database path before opening."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import chdir
import stat
import tempfile
import unittest

from axi import storage


class LedgerBoundary(unittest.TestCase):
    def test_all_file_checks_still_required(self):
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            root = Path(".axi")
            root.mkdir()
            original = Path.lstat
            for suffix in ("","-shm","-wal","-journal"):
                target = root/("store.sqlite"+suffix)
                target.touch()
                for kind,links,attributes in ((stat.S_IFDIR,1,0),(stat.S_IFREG,2,0),
                                              (stat.S_IFREG,0,0),(stat.S_IFREG,1,1024)):
                    def observe(path):
                        if path == target:
                            return SimpleNamespace(st_mode=kind,st_nlink=links,st_file_attributes=attributes)
                        return original(path)
                    with self.subTest(suffix=suffix,kind=kind,links=links,attrs=attributes), \
                            patch.object(Path,"lstat",observe),patch.object(storage.sqlite3,"connect") as connect:
                        with self.assertRaisesRegex(ValueError,"unsafe database"):
                            with storage.ledger():
                                self.fail("unsafe connection")
                        connect.assert_not_called()
                target.unlink()

    def test_open_reader_does_not_block_writer(self):
        from concurrent.futures import ThreadPoolExecutor
        from axi.audit import _inspect
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            with storage.ledger():
                pass

            def write():
                with storage.ledger() as db:
                    db.execute("BEGIN IMMEDIATE")
                    db.execute("CREATE TABLE concurrent_probe(n INTEGER)")
                return True

            with ThreadPoolExecutor(max_workers=1) as executor:
                self.assertTrue(_inspect(lambda db, root: executor.submit(write).result(timeout=8)))
            with storage.ledger() as db:
                self.assertEqual(db.execute("SELECT count(*) FROM concurrent_probe").fetchone(),(0,))

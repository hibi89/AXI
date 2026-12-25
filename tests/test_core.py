import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from axi.__main__ import solve
from axi.storage import Broker, execute, ledger, publish, report, submit
from axi.task import parse, relative, validate

SPEC = Path(__file__).resolve().parents[1] / "fixtures" / "audit.json"


class Core(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.task = parse(SPEC.read_bytes())

    def cli(self, *args):
        return json.loads(subprocess.check_output([sys.executable, "-I", "-m", "axi", *args]))

    def test_restart(self):
        run = self.cli("task", "submit", "--spec", SPEC)["run_id"]
        result = self.cli("run", run)
        self.assertEqual(self.cli("report", "--run", run), result)
        self.assertEqual(result["events"][-1]["state"], "COMPLETED")
        sha = result["events"][-1]["detail"]["artifact"]
        self.assertEqual(parse((Path(".axi/objects") / sha).read_bytes())["requirements"], ["R1"])
        with self.assertRaises(ValueError):
            execute(run, solve)

    def test_unknown(self):
        with self.assertRaises(ValueError):
            parse('{"n":1,"n":2}')
        for key, bad in (("family", "UNKNOWN"), ("approved_capabilities", ["exec"]), ("extra", 1)):
            with self.assertRaises(ValueError):
                validate({**self.task, key: bad})

    def test_paths(self):
        for bad in ("../out", "/abs", "C:/out", "aux.txt", "file:ads", "a\\b", "a//b", "a."):
            with self.assertRaises(ValueError):
                relative(bad)
        for op, name in (("exec", "out/result.json"), ("scratch-write", "other")):
            with self.assertRaises(PermissionError):
                Broker(Path("."), self.task).execute(op, name, {})

    def test_links(self):
        Path("original").mkdir()
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", "out", "original"], check=True)
        else:
            Path("out").symlink_to("original", target_is_directory=True)
        with self.assertRaises((ValueError, OSError)):
            publish(Path("."), "out/result.json", b"data")
        self.assertFalse(list(Path("original").iterdir()))

    def test_existing(self):
        publish(Path("."), "original", b"keep")
        with self.assertRaises(FileExistsError):
            publish(Path("."), "original", b"new")
        self.assertEqual(Path("original").read_bytes(), b"keep")

    def test_rollback(self):
        run = submit(self.task)
        with self.assertRaises(RuntimeError):
            with ledger() as db:
                db.execute("INSERT INTO receipts(id,state,detail) VALUES(?, 'FAILED','{}')", (run,))
                reader = sqlite3.connect(".axi/store.sqlite")
                self.assertEqual(reader.execute("SELECT count(*) FROM receipts").fetchone()[0], 1)
                reader.close()
                raise RuntimeError()
        self.assertEqual(len(report(run)["events"]), 1)
        with self.assertRaises(sqlite3.IntegrityError):
            with ledger() as db:
                db.execute("DELETE FROM receipts")

    def test_denial(self):
        run = submit({**self.task, "approved_capabilities": []})
        with self.assertRaises(PermissionError):
            execute(run, solve)
        self.assertEqual(report(run)["events"][-1]["state"], "HOLD")

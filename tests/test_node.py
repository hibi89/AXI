import json
import os
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from axi.backend import solve_settlement
from axi.node import Container, ENTRY, HEADER, operate, pack, sha, write_package
from axi.registry import change, extract, verify
from axi.storage import execute, submit

SPEC = Path(__file__).resolve().parents[1] / "fixtures" / "settlement.json"


class Node(unittest.TestCase):
    def setUp(self):
        self.raw = pack([("control", 1, b"a"), ("step", 2, b"b"), ("resource", 3, b"c")])

    def test_lazy(self):
        reader = Container(self.raw)
        self.assertEqual(reader.loaded, [])
        self.assertEqual(reader.load("step", 2), b"b")
        self.assertEqual(reader.loaded, ["step"])
        with self.assertRaises(ValueError):
            reader.load("control", 3)
        self.assertEqual(reader.verify(), sha(self.raw).hex())

    def test_corruption(self):
        for i in range(len(self.raw)):
            with self.assertRaises(ValueError, msg=str(i)):
                Container(self.raw[:i] + bytes([self.raw[i] ^ 1]) + self.raw[i+1:]).verify()
            with self.assertRaises(ValueError):
                Container(self.raw[:i])

    def test_bad_index(self):
        header = list(HEADER.unpack_from(self.raw))
        start = header[4]
        second = ENTRY.size + len("control")
        for field, value in [(0, self.raw[start:start+16]), (1, 1), (2, 3), (3, 1),
                             (4, 64), (4, start), (5, 100000000), (7, 0)]:
            index = bytearray(self.raw[start:])
            values = list(ENTRY.unpack_from(index, second))
            values[field] = value
            ENTRY.pack_into(index, second, *values)
            header[-1] = sha(index)
            with self.assertRaises(ValueError):
                Container(HEADER.pack(*header) + self.raw[64:start] + index)
        for name in ("../x", "/abs", "a:b", "control"):
            with self.assertRaises(ValueError):
                pack([("control", 1, b"a"), (name, 3, b"b")])

    def test_export_run_revoke(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        task = json.loads(SPEC.read_bytes())
        run = submit(task)
        execute(run, solve_settlement)
        name = extract(run)["node"]
        verify(name, 1)
        change(name, 1, "promote", "test")
        path = Path(write_package(name)["file"])
        self.assertFalse(operate(Namespace(op="inspect", file=path))["payloads_verified"])
        self.assertEqual(operate(Namespace(op="validate", file=path))["trust"], "UNASSESSED")
        def again():
            return operate(Namespace(op="run", file=path, run_id=submit(task)))
        result = again()
        self.assertEqual(result["events"][-2]["detail"]["route"], "AXNODE")
        side = Path(str(path) + ".axi.json")
        original = side.read_bytes()
        side.write_text("{}")
        with self.assertRaises(ValueError):
            again()
        side.write_bytes(original)
        change(name, 1, "revoke", "test")
        with self.assertRaises(PermissionError):
            again()

"""Paired full reads with the same input bytes and different maximum sizes."""
from argparse import Namespace
from contextlib import chdir
import json
import os
from pathlib import Path
from statistics import median
import tempfile
import time
import unittest
from unittest.mock import patch

from axi import node
from axi.backend import solve_settlement
from axi.registry import extract, verify, change
from axi.storage import execute, submit
from test_stream_read import SMALL, observe, peak
from wire_reference import bounded as baseline

MIB = 1 << 20


class BoundedReads(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.path = Path("합성 자료.bin")

    def measure(self, label, path, limit):
        size = path.stat().st_size
        expected, old = observe(path,limit,baseline)
        actual, current = observe(path,limit,node.bounded)
        self.assertEqual(expected,actual)
        self.assertEqual(old,[(0,limit+1,size)])
        self.assertEqual(current,[(0,size,size)])
        del actual
        readers = (baseline,node.bounded)
        peaks = [peak(reader,path,limit) for reader in readers]
        times = [[],[]]
        for turn in range(13):
            for i in ((1,0) if turn%2 else (0,1)):
                start = time.perf_counter_ns()
                raw = readers[i](path,limit)
                elapsed = time.perf_counter_ns()-start
                self.assertEqual(raw,expected)
                del raw
                if turn:
                    times[i].append(elapsed)
        a,b = [median(row) for row in times]
        investigate = b>=a*1.2 if size==8*MIB else b-a>=1_000_000
        print("BOUND_COST",json.dumps(dict(label=label,limit=limit,size=size,
              requested=[old[0][1],current[0][1]],peak=peaks,median=[a,b],ns=times,
              investigate=investigate)),flush=True)
        if limit==64*MIB:
            if size==8*MIB:
                self.assertLessEqual(peaks[1]*4,peaks[0])
            else:
                self.assertLess(peaks[1],MIB)

    def test_limits_and_cost(self):
        self.assertEqual(SMALL.stat().st_size,517)
        for limit in (65536,MIB,64*MIB):
            self.measure("small",SMALL,limit)
        self.path.write_bytes(b"x"*(8*MIB))
        self.measure("large",self.path,64*MIB)
        for data in (b"", b"1234"):
            self.path.write_bytes(data)
            self.assertEqual(node.bounded(self.path,len(data)),data)
            self.assertEqual(node.bounded(self.path,65536),baseline(self.path,65536))
        with patch.object(Path,"open",side_effect=AssertionError("opened oversize")):
            with self.assertRaises(ValueError):
                node.bounded(self.path,3)
        with self.assertRaisesRegex(ValueError,"short package read"):
            observe(self.path,4,node.bounded,short=1)

    def test_file_change(self):
        other = Path("교체.bin")
        other.write_bytes(b"same")
        real = node._read_exact
        for action in ("grow","swap","shrink"):
            with self.subTest(action=action):
                self.path.write_bytes(b"same")
                initial = self.path.lstat()
                alt = other.lstat() if action=="swap" and os.name=="nt" else None
                def changed(source,amount):
                    result = real(source,amount)
                    if action=="grow":
                        with self.path.open("ab") as f:
                            f.write(b"!")
                    elif action=="shrink":
                        self.path.write_bytes(b"")
                    elif not alt:
                        os.replace(other,self.path)
                    return result
                original = Path.lstat
                observations = iter([initial,alt])
                def stat(path):
                    return next(observations) if alt else original(path)
                with patch.object(node,"_read_exact",changed), patch.object(Path,"lstat",stat):
                    with self.assertRaisesRegex(ValueError,"changed package"):
                        node.bounded(self.path,MIB)

    def test_approved_files(self):
        task = json.loads((Path(__file__).resolve().parents[1]/"fixtures/settlement.json").read_bytes())
        run = submit(task)
        expected = execute(run,solve_settlement)["events"][-1]["detail"]["artifact"]
        key = extract(run)["node"]
        verify(key,1)
        change(key,1,"promote","synthetic")
        path = Path(node.write_package(key)["file"])
        meta = Path(str(path)+".axi.json")
        self.measure("node",path,node.MAX_SIZE)
        self.measure("sidecar",meta,65536)
        self.assertEqual(node.preflight(path)["status"],"MATCH")
        rows = node.operate(Namespace(op="run",file=path,run_id=submit(task)))["events"]
        self.assertEqual(rows[-1]["detail"]["artifact"],expected)
        self.assertEqual(rows[-2]["detail"]["model_calls"],0)
        data = meta.read_bytes()
        meta.write_bytes(data[:-1])
        self.assertEqual(node.preflight(path)["status"],"HOLD")
        meta.write_bytes(data)
        change(key,1,"revoke","withdraw")
        self.assertEqual(node.preflight(path)["status"],"HOLD")

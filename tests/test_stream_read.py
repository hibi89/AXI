"""Predeclared read-only AXNODE costs. Synthetic inputs, OS cache left intact."""
from contextlib import chdir
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import tempfile
import time
import tracemalloc
import unittest
from unittest.mock import patch

from axi import node
import wire_reference as old

SMALL = Path(__file__).resolve().parents[1]/"docs/offline/examples/hangul.axnode"


def large():
    blob = b"A"*(8<<20)
    return node.pack([("control",1,b"{}")]+[("data"+str(i),3,blob) for i in range(4)])


def baseline(path, verify):
    obj = old.Container(old.bounded(path,old.MAX_SIZE), inspection=True)
    if verify:
        return dict(envelope_sha256=obj.verify(),trust="UNASSESSED")
    return dict(entries=obj.entries,payloads_verified=False)


def stream(path, verify):
    return node.inspect_file(path,verify=verify)


class Observed:
    def __init__(self, file, calls, short=0):
        self.file, self.calls, self.short = file,calls,short

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.file.close()

    def __getattr__(self,key):
        return getattr(self.file,key)

    def read(self,n):
        start = self.file.tell()
        data = self.file.read(n)
        self.calls.append((start,n,len(data)))
        return data[:-1] if len(self.calls)==self.short else data


def observe(path, verify, reader=stream, short=0):
    calls = []
    real = Path.open
    with patch.object(Path,"open",lambda p,*a,**kw: Observed(real(p,*a,**kw),calls,short)):
        result = reader(path,verify)
    return result,calls


def peak(fn, path, verify):
    tracemalloc.start()
    try:
        fn(path,verify)
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


class StreamRead(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.path = Path("사본.axnode")

    def test_pairs(self):
        for label in ("small","large"):
            path = self.path
            path.write_bytes(SMALL.read_bytes() if label=="small" else large())
            size = path.stat().st_size
            with path.open("rb") as file:
                index_size = node.HEADER.unpack(file.read(64))[5]
            for verify in (False,True):
                with self.subTest(label=label,verify=verify):
                    expected,old_reads = observe(path,verify,baseline)
                    actual,calls = observe(path,verify)
                    self.assertEqual(actual,expected)
                    self.assertEqual(sum(s for _,_,s in old_reads),size)
                    logical = sum(n for _,n,_ in calls)
                    self.assertEqual(logical,size if verify else 64+index_size)
                    self.assertEqual(calls[:2],[(0,64,64),(size-index_size,index_size,index_size)])
                    self.assertLessEqual(max(n for _,n,_ in calls),256<<10)
                    if verify:
                        cursor = 0
                        for start,n,read in sorted(calls):
                            self.assertEqual((start,n),(cursor,read))
                            cursor += n
                        self.assertEqual(cursor,size)
                    peaks = [peak(f,path,verify) for f in (baseline,stream)]
                    times = [[],[]]
                    for turn in range(7):
                        for idx in ((1,0) if turn%2 else (0,1)):
                            fn = (baseline,stream)[idx]
                            start = time.perf_counter_ns()
                            result = fn(path,verify)
                            elapsed = time.perf_counter_ns()-start
                            self.assertEqual(result,expected)
                            if turn:
                                times[idx].append(elapsed)
                    medians = [median(s) for s in times]
                    print("WIRE_COST",json.dumps(dict(label=label,mode="validate" if verify else "inspect",
                          size=size,logical=logical,peak=peaks,ns=times,median=medians,
                          investigate=medians[1]>=1.2*medians[0])),flush=True)
                    if label=="large":
                        self.assertLessEqual(peaks[1]*4,peaks[0])

    def test_physical_order(self):
        raw = SMALL.read_bytes()
        magic,major,minor,count,offset,length,_ = node.HEADER.unpack_from(raw)
        index = raw[offset:]
        parts = []
        while index:
            width = node.ENTRY.size+node.ENTRY.unpack_from(index)[-1]
            parts.append(index[:width])
            index = index[width:]
        reverse = b"".join(reversed(parts))
        header = node.HEADER.pack(magic,major,minor,count,offset,length,hashlib.sha256(reverse).digest())
        self.path.write_bytes(header+raw[64:offset]+reverse)
        for full in (False,True):
            self.assertEqual(stream(self.path,full),baseline(self.path,full))
        for short in (1,2,3,7):
            with self.assertRaisesRegex(ValueError,"short package read"):
                observe(self.path,True,short=short)

    def test_change_while_reading(self):
        raw = SMALL.read_bytes()
        other = Path("replacement.axnode")
        other.write_bytes(raw)
        real = node._read_exact
        for full in (False,True):
            for action in ("grow","replace"):
                with self.subTest(full=full,action=action):
                    self.path.write_bytes(raw)
                    def changing(source,n):
                        data = real(source,n)
                        if source.tell()==64:
                            if action=="grow":
                                with self.path.open("ab") as out:
                                    out.write(b"x")
                            elif os.name!="nt":
                                other.write_bytes(raw)
                                os.replace(other,self.path)
                        return data
                    # Windows denies replacing an open handle. Supply metadata of
                    # a different real file at the final path check on that OS.
                    original = Path.lstat
                    swapped = action=="replace" and os.name=="nt"
                    initial = original(self.path)
                    alternate = original(other) if swapped else initial
                    checks = iter([initial,alternate])
                    def lookup(p):
                        return next(checks) if swapped else original(p)
                    with patch.object(node,"_read_exact",changing),patch.object(Path,"lstat",lookup):
                        with self.assertRaisesRegex(ValueError,"changed package"):
                            stream(self.path,full)

    def test_invalid_ranges(self):
        raw = SMALL.read_bytes()
        fields = list(node.HEADER.unpack_from(raw))
        for index,value in ((3,65),(4,63),(5,2**63)):
            bad = fields.copy()
            bad[index]=value
            self.path.write_bytes(node.HEADER.pack(*bad)+raw[64:])
            for verify in (False,True):
                with self.assertRaises(ValueError):
                    stream(self.path,verify)

    @unittest.skipUnless(os.name=="nt" or os.environ.get("DISPLAY"),"requires desktop")
    def test_workbench_reads(self):
        from axi import ui
        from desktop_support import desktop_window
        desk = ui.Desk(desktop_window(self,ui.tk))
        self.addCleanup(desk.worker.shutdown)
        self.path.write_bytes(large())
        expected,calls = observe(self.path,False)
        with patch.object(ui.filedialog,"askopenfilename",return_value=str(self.path)), \
             patch.object(node,"_read_exact",wraps=node._read_exact) as read:
            desk.inspect()
        self.assertEqual(json.loads(desk.view.get("1.0","end")),expected["entries"])
        self.assertEqual([c.args[1] for c in read.call_args_list],[n for _,n,_ in calls])

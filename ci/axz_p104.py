"""Disjoint Windows test assignment; collect counts and IDs for union verification."""
import unittest
import os
from pathlib import Path
import json
import hashlib
import io
import sys


def flatten(s):
    for x in s:
        if isinstance(x,unittest.TestSuite):
            yield from flatten(x)
        else:
            yield x


def run():
    assert sys.platform=="win32"
    slot = int(os.environ["PART"])
    cases = sorted(flatten(unittest.defaultTestLoader.discover("tests")),key=lambda t:t.id())
    ids = [x.id() for x in cases]
    assert len(set(ids))==len(ids)==519,len(ids)
    selected = cases[slot::6]
    log = io.StringIO()
    report = unittest.TextTestRunner(stream=log,verbosity=0).run(unittest.TestSuite(selected))
    line = dict(method="part_"+str(slot),tested=report.testsRun,missed=len(report.errors)+len(report.failures),
                skipped=len(report.skipped),total=len(ids),universe=hashlib.sha256(json.dumps(ids).encode()).hexdigest(),
                indexes=list(range(slot,len(ids),6)),errors=[x.id() for x,y in report.errors+report.failures])
    print("LAB_RESULT "+json.dumps(line),flush=True)
    if not report.wasSuccessful():
        print(log.getvalue()[-1500:])
    assert report.wasSuccessful() and report.testsRun==len(selected)

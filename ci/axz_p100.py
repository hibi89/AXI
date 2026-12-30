"""Regression run for the existing product, the public review artifact and the model-free path."""
from pathlib import Path
import re
import sys
import subprocess
from time import monotonic
from axz_p64 import emit
from axz_p98 import run as kit
from axz_p87 import run as transfer
from axz_p81 import run as windows
from axz_p76 import check as adapter
from axz_p84 import run as deny


def execute(label,args,limit):
    start = monotonic()
    p = subprocess.run([sys.executable,"-I","-B",*args],stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT,timeout=limit)
    lines = p.stdout.decode(errors="replace").splitlines()
    count = re.search(r"Ran (\d+) tests?",p.stdout.decode(errors="replace"))
    evidence = [l[:200] for l in lines if l.startswith(("Ran ","OK","FAILED","MVP_ZIP ","ERROR: ","FAIL: "))]
    emit(method=label,tested=int(count.group(1)) if count else 1,
         missed=int(p.returncode!=0),exit=p.returncode,evidence=evidence[:12],
         seconds=round(monotonic()-start,3))
    if p.returncode:
        for line in lines[-15:]:
            print(line[:300])
    return p.returncode==0


def run():
    for fn in (kit,windows,adapter,transfer,deny):
        fn()
    checked = execute("existing_mvp",["ci/check_mvp.py"],280)
    tests = execute("existing_tests",["-m","unittest","discover","-s","tests"],685)
    assert checked and tests

"""Isolate the review script and compare exact outputs, startup and footprint."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import statistics
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import axi_review as offline
import axz_p27 as old
from axz_p28 import exercise
from axz_p20 import examples
from axz_p21 import fresh
from axz_p23 import corpus
from axz_p25 import challenge
from axz_p26 import held
from axz_p30 import FORMS


def run():
    audit = exercise(offline.cli)
    assert audit["missed"]==0
    specs = [dict(old.fixed(),request=s) for s,y in examples()+fresh()+corpus()+challenge()+held()]
    for source in FORMS.values():
        specs.append(dict(old.fixed(),source=source,fields=dict(receipt="ref",vendor="shop",cents="minor")))
    for spec in specs:
        assert offline.preview(spec)==old.preview(spec)
    lookup = dict(old.fixed(),request="중복을 빼 줘")
    ref = old.preview(lookup)["reference"]
    for option in (0,1,False,None):
        choice = dict(reference=ref,option=option)
        assert offline.preview(lookup,choice)==old.preview(lookup,choice)
    with TemporaryDirectory() as tmp:
        standalone = Path(tmp)/"axi_review.py"
        shutil.copyfile(offline.__file__,standalone)
        files = [old.__file__,str(standalone)]
        elapsed = [[],[]]
        for trial in range(12):
            spec = [old.fixed(),lookup,specs[-1]][trial%3]
            raw = json.dumps(dict(spec=spec)).encode()
            expected = old.preview(spec)
            for i in ([0,1] if trial%2==0 else [1,0]):
                start = perf_counter_ns()
                proc = subprocess.run([sys.executable,"-I","-B",files[i]],input=raw,
                       capture_output=True,timeout=15,cwd=tmp)
                elapsed[i].append(perf_counter_ns()-start)
                assert proc.returncode==(3 if expected["status"]=="CHOOSE" else 0),proc.stderr
                assert json.loads(proc.stdout)==expected
        assert list(Path(tmp).iterdir())==[standalone]
        print("LAB_RESULT "+json.dumps(dict(method="standalone",tested=len(specs)+4,
              missed=0,audit=audit["tested"],size=standalone.stat().st_size,
              median_ms=[round(statistics.median(x)/1e6,2) for x in elapsed],
              wins=sum(b<a for a,b in zip(*elapsed)),ns=elapsed),sort_keys=True))

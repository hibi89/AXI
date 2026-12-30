"""B0..B5 with loopback CPU and ten explicitly supplied public development plans."""
from contextlib import chdir
from tempfile import TemporaryDirectory
import random
import sys
from time import monotonic
from axi import arms
from axi.task import digest
from axz_p64 import (MODEL,LIMIT,SEED,dataset,bench,emit,runtime,WEIGHTS,BINARY,usage,report)
from axz_p65 import Bare
from axz_p66 import disjoint
from axz_p71 import establish


def trial(order):
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    tasks,oracle,a,b = dataset()
    checks = disjoint(tasks,oracle)
    with TemporaryDirectory() as tmp,chdir(tmp),runtime() as (child,ms):
        started = monotonic()
        records = establish(tasks,checks)
        entries = arms.freeze(tasks)
        setup = round((monotonic()-started)*1000,2)
        assert len(entries)==10
        random.Random(order).shuffle(tasks)
        both = list(arms.ARMS)
        rows = {m:[] for m in both}
        cache = {}
        emit(method="manifest",tested=0,missed=0,requests=a,oracle=b,weights=WEIGHTS[2],
             binary=BINARY[2],order=order,seed=SEED,limit=LIMIT,context=1024,start_ms=ms,
             setup_ms=setup,plans=digest({k:v[2] for k,v in records.items()}),checks=digest(checks))
        for i,t in enumerate(tasks):
            k = (i+order)%len(both)
            for m in both[k:]+both[:k]:
                r = bench.measure(t,oracle[t["id"]],"model",{},MODEL,m,Bare,entries,cache)
                rows[m].append(r)
            if i%5==4:
                print("finished",i+1,flush=True)
        for m in both:
            report(m,rows[m])
        emit(method="server",tested=0,missed=0,peak_kib=usage(child.pid))
        assert len(cache)==10
        for m in both:
            assert len(rows[m])==40
            for x in rows[m]:
                known = x["id"] in records
                if m in ("B3","B4","B5") and known:
                    assert x["usage"]==[] and x["candidate_hash"]==records[x["id"]][2]
                else:
                    assert 1<=len(x["usage"])<=2
                    assert x["route"]==("model-context" if m=="B2" and known else "model")


def run():
    trial(7201)

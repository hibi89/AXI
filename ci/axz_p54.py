"""Balanced paired comparison, single session, no change to approval authority."""
from axz_p50 import CASES,EXPECTED
from axz_p53 import Bound
from axz_p43 import flow
from axi.task import digest
from contextlib import chdir
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from statistics import median
import random
import json


def measure(selective,stream):
    with TemporaryDirectory() as tmp,chdir(tmp):
        session = Bound()
        session.selective = selective
        out = []
        start = perf_counter_ns()
        for case,expected,amount in stream:
            steps = []
            status = flow(case,steps,session,amount)
            assert status==expected
            out.append([status,steps])
        elapsed = (perf_counter_ns()-start)//1000
        assert session.calls.count("research.evidence")==len(stream)
        assert session.calls.count("workflow.events")==4
        assert not {"research.evidence","workflow.events"}.intersection(session.hits)
        return dict(trace=digest(out),us=elapsed,calls=len(session.calls),hits=len(session.hits))


def run():
    for kind in ("fixed","changing"):
        pairs = []
        for trial in range(6):
            stream = [(case,expected,301+trial if kind=="fixed" else 700+trial*100+i)
                      for i,(case,expected) in enumerate(zip(CASES,EXPECTED,strict=True))]
            random.Random(5410+trial).shuffle(stream)
            pair = {}
            for selective in ([False,True] if trial%2==0 else [True,False]):
                pair["selected" if selective else "full"] = measure(selective,stream)
            assert pair["full"]["trace"]==pair["selected"]["trace"]
            assert pair["full"]["calls"]==pair["selected"]["calls"]+pair["selected"]["hits"]
            pairs.append(pair)
        wins = sum(p["selected"]["us"]<p["full"]["us"] for p in pairs)
        times = [median(p[k]["us"] for p in pairs) for k in ("full","selected")]
        print("LAB_RESULT "+json.dumps(dict(method=kind,tested=72,missed=0,wins=wins,
              median_us=times,pairs=pairs),sort_keys=True),flush=True)

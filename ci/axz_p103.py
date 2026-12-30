"""Inject a runtime failure while keeping the existing registry route live."""
from contextlib import chdir
from tempfile import TemporaryDirectory
import subprocess
from collections import Counter
from axz_p64 import dataset,bench,emit
from axz_p66 import disjoint
from axz_p71 import establish
from axi import arms
from axi_model_gate import Session


def run():
    def failed(t):
        raise RuntimeError((17,"diagnostic must not be exposed"))
    with TemporaryDirectory() as tmp,chdir(tmp):
        tasks,oracle,a,b = dataset()
        records = establish(tasks,disjoint(tasks,oracle))
        entries = arms.freeze(tasks)
        session = Session(failed)
        events = Counter()
        cache = {}
        for trial in range(2):
            for t in tasks:
                if arms.find(t,entries):
                    r = bench.measure(t,oracle[t["id"]],"replay",{},None,"B5",None,entries,cache)
                    assert r["status"]=="PASS" and not r["usage"]
                    events[r["route"]]+=1
                else:
                    view = session.propose(t)
                    assert view.reason=="model_exit_17" and view.expression is None
                    events[view.state]+=1
        assert events==dict(axnode=10,**{"compiled-reuse":10},FAILED=1,HOLD=59)
        assert session.attempts==1
        emit(method="injected",tested=80,missed=0,events=events,attempts=session.attempts)
    for exc in (FileNotFoundError(),subprocess.TimeoutExpired("test",1),UnicodeError()):
        def fail(_):
            raise exc
        s = Session(fail)
        assert s.propose({}).state=="FAILED" and s.propose({}).state=="HOLD" and s.attempts==1
    for exc in (ValueError("input"),RuntimeError("unexpected")):
        def bug(_):
            raise exc
        try:
            Session(bug).propose({})
        except Exception as caught:
            assert caught is exc
        else:
            raise AssertionError("unexpected failure hidden")
    fresh = Session(lambda r:(r,0,None))
    assert fresh.propose(None).state=="HOLD"
    assert fresh.propose("x+1").state=="UNVERIFIED" and fresh.attempts==2
    emit(method="failure_types",tested=7,missed=0)

"""Crash inside each pure operation, not just between workflow steps."""
from pathlib import Path
import sys
import os
import json
import subprocess
import hashlib
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from axi import storage,domains,backend
from axi.task import digest
from axz_p43 import flow
from axz_p44 import once


def deterministic(t):
    if t["family"] in domains.DOMAINS:
        return domains.solve_domain(t)
    backend.check_contract(t)
    plan = backend.compile_plan(t["case"])
    value = backend.apply(t["case"],plan)
    return value,dict(route="L1",plan=plan,model_calls=0,decision=value["status"])


def work(cut):
    steps = []
    def runner(t):
        slot = len(steps)
        rid = once("synthetic/"+str(slot),t)
        events = storage.report(rid)["events"]
        state = events[-1]["state"]
        if state in ("QUEUED","RUNNING","EVALUATING"):
            lock = dict(kind="lab.pure.v1",task=digest(t),slot=slot)
            def solve(spec):
                value = deterministic(spec)
                if cut==slot*3:
                    os._exit(83)
                return value
            original = storage.publish
            def publish(root,name,raw):
                result = original(root,name,raw)
                if cut==slot*3+(1 if name=="out/result.json" else 2):
                    os._exit(83)
                return result
            with patch.object(storage,"publish",publish):
                events = storage.execute(rid,solve,lock=lock,resume=state!="QUEUED")["events"]
        assert events[-1]["state"]=="COMPLETED",events[-1]
        output = Path(".axi/workspaces",rid,"out/result.json")
        assert hashlib.sha256(output.read_bytes()).hexdigest()==events[-1]["detail"]["artifact"]
        steps.append(rid)
        return rid,events
    trace = []
    assert flow("clean",trace,runner)=="REPORT"
    with storage.ledger() as db:
        assert db.execute("SELECT COUNT(*) FROM tasks").fetchone()==(5,)
        assert db.execute("SELECT COUNT(*) FROM receipts WHERE state='COMPLETED'").fetchone()==(5,)
        assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
    print(json.dumps([steps,digest(trace)]))


def launch(tmp,point):
    p = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),str(point)],
                       cwd=tmp,capture_output=True,timeout=40)
    assert p.returncode==(83 if point>=0 else 0),p.stderr
    if point<0:
        return json.loads(p.stdout)


def run():
    results = set()
    for cut in range(15):
        with TemporaryDirectory() as tmp:
            launch(tmp,cut)
            first = launch(tmp,-1)
            second = launch(tmp,-1)
            assert first==second and len(set(first[0]))==5
            results.add(first[1])
    assert len(results)==1
    print("LAB_RESULT "+json.dumps(dict(method="inner_restart",tested=15,missed=0,
             trace=results.pop()),sort_keys=True))


if __name__=="__main__" and len(sys.argv)==2:
    work(int(sys.argv[1]))

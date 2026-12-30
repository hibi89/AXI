"""Independent Windows re-check. Preserve first error code and aggregate all failures."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from time import monotonic
import subprocess
import random
from axz_p89 import launch,guard
from axz_p93 import infer
from axz_p64 import dataset,bench,emit,digest
from axz_p66 import disjoint
from axz_p71 import establish
from axi import arms


def solve(t,probes,entries,cache):
    start = monotonic()
    error = None
    if entries and arms.find(t,entries):
        r = bench.measure(t,probes,"replay",{},None,"B5",None,entries,cache)
        route = r["route"]
        passed = r["passed"]
        h = r["candidate_hash"]
        if r["errors"]:
            error = "replay"
        calls = 0
    else:
        route,calls = "unverified",1
        try:
            expr,_,_ = infer(t)
        except (RuntimeError,OSError,subprocess.TimeoutExpired,UnicodeError) as e:
            error = [type(e).__name__,e.args[0][0] if type(e) is RuntimeError else None]
            expr = None
        passed = bench.score(bench.Program(expr),probes)[0] if expr else 0
        h = digest(expr) if expr else None
    return [t["id"],route,passed,len(probes),calls,round((monotonic()-start)*1000,2),h,error]


def worker():
    guard()
    tasks,oracle,a,b = dataset()
    start = monotonic()
    checks = disjoint(tasks,oracle)
    records = establish(tasks,checks)
    entries = arms.freeze(tasks)
    setup = round((monotonic()-start)*1000,2)
    assert len(entries)==10
    emit(method="manifest",tested=0,missed=0,request=a,oracle=b,order=10101,setup_ms=setup,
         plan=digest({k:v[2] for k,v in records.items()}))
    cache = {}
    for trial in range(1):
        todo = tasks[:]
        random.Random(10101+trial).shuffle(todo)
        groups = {"model":[],"hybrid":[]}
        for i,t in enumerate(todo):
            for m in ("model","hybrid")[::(-1)**(trial+i)]:
                groups[m].append(solve(t,oracle[t["id"]],entries if m=="hybrid" else None,cache))
        for m,rows in groups.items():
            key = m+str(trial)
            for j in range(0,40,8):
                sub = rows[j:j+8]
                emit(method=key+"_"+str(j),tested=len(sub),missed=sum(x[2]!=x[3] for x in sub),
                     columns="task,route,passed,total,calls,ms,expression_sha,error",rows=sub)
            emit(method=key,tested=40,missed=sum(x[2]!=x[3] for x in rows),
                 calls=sum(x[4] for x in rows),faults=sum(x[7]!=None for x in rows),
                 known=sum(x[2]==x[3] and x[0] in records for x in rows),
                 unseen_registry=sum(x[2]==x[3] and x[0] not in records for x in rows),
                 ms=round(sum(x[5] for x in rows)+(setup if m=="hybrid" and not trial else 0),2))
        assert len(cache)==10


def run():
    if sys.platform!="win32":
        emit(method="linux_not_repeated",tested=0,missed=0)
        return
    launch(__file__,500)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    worker()

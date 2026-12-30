"""Integrated CPU trial. Exact local reuse or cold proposal, never approve a model output."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
import random
import subprocess
from time import monotonic
from axz_p89 import launch,guard
from axz_p93 import infer
from axz_p64 import dataset,bench,emit,digest
from axz_p66 import disjoint
from axz_p71 import establish
from axi import arms


def worker():
    guard()
    tasks,oracle,a,b = dataset()
    checks = disjoint(tasks,oracle)
    start = monotonic()
    registered = establish(tasks,checks)
    entries = arms.freeze(tasks)
    assert len(registered)==len(entries)==10
    setup = round((monotonic()-start)*1000,2)
    random.Random(9901).shuffle(tasks)
    emit(method="manifest",tested=0,missed=0,request=a,oracle=b,setup_ms=setup,order=9901,
         plans=digest({k:v[2] for k,v in registered.items()}))
    cache = {}
    gen,reuse = [],[]
    for t in tasks:
        key = t["id"]
        # No oracle/labels sent to inference. One cold call shared analytically across policies.
        error = None
        start = monotonic()
        try:
            expr,_,message = infer(t)
        except (OSError,RuntimeError,UnicodeError,subprocess.TimeoutExpired) as e:
            expr,message,error = None,None,type(e).__name__
        ms = round((monotonic()-start)*1000,2)
        probes = oracle[key]
        passed = bench.score(bench.Program(expr),probes)[0] if expr else 0
        gen.append([key,passed,len(probes),digest(expr) if expr else None,ms,error,message])
        if arms.find(t,entries):
            for turn in range(2):
                x = bench.measure(t,probes,"replay",{},None,"B5",None,entries,cache)
                assert x["route"]==("axnode" if turn==0 else "compiled-reuse") and not x["usage"]
                reuse.append([key,turn,x["status"],round(x["wall_ns"]/1e6,2),x["candidate_hash"]])
    for i in range(0,40,8):
        part = gen[i:i+8]
        emit(method="proposals_"+str(i),tested=len(part),missed=sum(x[1]!=x[2] for x in part),
             columns="id,passed,total,expr,ms,error,request_digest",rows=part)
    for turn in (0,1):
        part = [x for x in reuse if x[1]==turn]
        emit(method="local_"+str(turn),tested=len(part),missed=sum(x[2]!="PASS" for x in part),
             rows=part,columns="id,turn,status,ms,expression_sha256")
    total = sum(x[4] for x in gen)
    known = [x for x in gen if x[0] in registered]
    other = [x for x in gen if x[0] not in registered]
    assert len(other)==30 and len(known)==10
    emit(method="cold_cli",tested=40,missed=sum(x[1]!=x[2] for x in gen),calls=40,
         wall_ms=round(total,2),known=sum(x[1]==x[2] for x in known),
         other=sum(x[1]==x[2] for x in other),faults=sum(bool(x[5]) for x in gen))
    emit(method="paired_projection",tested=40,missed=sum(x[1]!=x[2] for x in other)
         +sum(x[1]==0 and x[2]!="PASS" for x in reuse),calls=30,
         estimated_ms=round(setup+sum(x[4] for x in other)+sum(x[3] for x in reuse if x[1]==0),2),
         held_unverified=30)


def run():
    launch(__file__,900)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    worker()

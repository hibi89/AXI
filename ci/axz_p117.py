"""Evaluate selected programs on the whole unused finite domain after each trial."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from random import Random
from time import monotonic
from axz_p109 import Session,cli,emit,launch,guard,digest
from discovery_business import fresh
from discovery_compare import decide
from axz_p116 import all_correct


def trial():
    guard()
    cohort = list(fresh())
    emit(method="cohort",tested=12,missed=0,public=digest([(k,t,xs) for k,t,xs,_,_ in cohort]),
         evaluation=digest([(k,[(x,f(x)) for x in domain]) for k,t,xs,f,domain in cohort]))
    modes = ("direct","edit","union","split","check")
    for seed in range(3):
        session = Session(cli)
        rows = {m:[] for m in modes}
        Random(11710+seed).shuffle(cohort)
        for i,(k,t,xs,f,domain) in enumerate(cohort):
            n = (seed+i)%len(modes)
            for mode in modes[n:]+modes[:n]:
                start = monotonic()
                expr,route,calls,q,count = decide(t,xs,f,mode,session)
                ms = round(1000*(monotonic()-start))
                rows[mode].append((k,expr,route,calls,q,count,ms))
        judge = {k:(domain,f) for k,t,xs,f,domain in cohort}
        for mode,rs in rows.items():
            detail = [[k,"hold" if expr is None else "pass" if all_correct(expr,*judge[k]) else "wrong",
                       route,calls,q,count,ms] for k,expr,route,calls,q,count,ms in rs]
            emit(method=mode+str(seed),tested=len(rs),missed=sum(d[1]=="wrong" for d in detail),
                 held=sum(d[1]=="hold" for d in detail),passed=sum(d[1]=="pass" for d in detail),
                 calls=sum(d[3] for d in detail),queries=sum(d[4] for d in detail),
                 ms=sum(d[6] for d in detail),detail=detail)
        emit(method="session"+str(seed),tested=1,missed=int(bool(session.failure)),failure=session.failure)


def run():
    launch(__file__,630)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    trial()

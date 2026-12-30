"""One public benchmark. Proposals are frozen before any hidden scoring."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from random import Random
from axz_p89 import launch,guard
from axz_p64 import emit
from discovery_solver import Session,cli,propose,fitness,digest
from discovery_corpus import dataset

PINS = {
    "properties":("9882d1a46f2680d241474c79831dd0f6b208dd167ef5ebdbf47ec047a0ede3e1",
                  "6e6569c22e12a183d2232ad40c48f4f1685f303cbcc5e0b700b9f597e6d5c805"),
    "transfer":("54bae171bf57aa3ccf1fcf73e97a09d1017504a8ae9e2f0aebdba6c6a017eaa6",
                "eb5e02414eb3298b833dd723465730b5b39b7c1d53b7f773a9706477f0f89f07")}


def checked(group):
    packets,judge = dataset(group)
    assert (digest(packets),digest(judge))==PINS[group]
    return packets,judge


def report(mode,rows,judge):
    detail = []
    for key,(expr,meta) in rows.items():
        n = fitness(expr,judge[key])
        detail.append([key,meta["visible"],n,digest(expr) if expr else None,meta])
    emit(method=mode,tested=len(rows),missed=sum(v<4 or n<60 for _,v,n,_,_ in detail),
         calls=sum(x[4]["calls"] for x in detail),ms=round(sum(x[4]["ms"] for x in detail),2),
         false_accept=sum(v==4 and n<60 for _,v,n,_,_ in detail),
         held=sum(v<4 for _,v,n,_,_ in detail),all_hidden=sum(n==60 for _,v,n,_,_ in detail))
    for i in range(0,len(detail),4):
        part = detail[i:i+4]
        emit(method=mode+"_detail",tested=len(part),missed=sum(x[1]<4 or x[2]<60 for x in part),
             columns="id,visible/4,held_out/60,candidate_sha,trace",rows=part)


def worker(group,modes,seed,generate=propose):
    guard()
    packets,judge = checked(group)
    session = Session(cli)
    Random(seed).shuffle(packets)
    out = {m:{} for m in modes}
    for i,(key,task) in enumerate(packets):
        pos = i%len(modes)
        for mode in modes[pos:]+modes[:pos]:
            expr,meta = generate(task,mode,session)
            meta["visible"] = fitness(expr,task["examples"])
            out[mode][key] = expr,meta
    for m in modes:
        report(m,out[m],judge)
    emit(method="session",tested=1,missed=int(bool(session.failure)),attempts=session.attempts,
         failure=session.failure,order=seed,group=group)


def run():
    launch(__file__,620)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    worker("properties",["direct","span"],10901)

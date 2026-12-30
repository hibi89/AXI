"""Fresh calls in all three arms. No sharing except source and public examples."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from time import monotonic
from random import Random
from axz_p109 import checked,report,Session,cli,guard,launch,emit,propose,fitness
from discovery_edits import search

MODES = ("whole","search_then_model","model_then_search")


def combined(t,mode,session):
    started = monotonic()
    attempts = session.attempts
    meta = dict(reason=None,hits=0,route=None)
    order = {"whole":("model",),"search_then_model":("search","model"),
             "model_then_search":("model","search")}[mode]
    expr = None
    for route in order:
        if route=="model":
            expr,usage = propose(t,"direct",session)
            meta.update(reason=usage["reason"],prompt=usage["prompt"])
        else:
            count,hits = search(t,True)
            expr = hits[0][1] if hits else None
            meta.update(hits=len(hits),count=count)
        meta.update(visible=fitness(expr,t["examples"]),route=route)
        if meta["visible"]==len(t["examples"]):
            break
    return expr,dict(meta,ms=round((monotonic()-started)*1000,2),calls=session.attempts-attempts)


def trial(group,turns,order,modes=MODES,solve=combined):
    guard()
    packets,judge = checked(group)
    session = Session(cli)
    for trial in range(turns):
        work = list(packets)
        Random(order+trial).shuffle(work)
        rows = {m:{} for m in modes}
        for i,(key,t) in enumerate(work):
            shift = (trial+i)%len(modes)
            for mode in modes[shift:]+modes[:shift]:
                rows[mode][key] = solve(t,mode,session)
        for m in modes:
            report(m+"_"+str(trial),rows[m],judge)
        emit(method="session_"+str(trial),tested=1,missed=int(bool(session.failure)),
             attempts_so_far=session.attempts,failure=session.failure,order=order+trial,group=group)


def run():
    launch(__file__,620)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    trial("properties",3,11101)

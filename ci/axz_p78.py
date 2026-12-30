"""Explore style and operator transfer on a bounded time-series family."""
from itertools import product
from collections import Counter
import random
import sys
from axz_p64 import bench,emit,runtime,MODEL
from axz_p76 import Capture,Replay,convert
from axz_p77 import BOUNDS,NAMES,sample
from axi.task import digest

OPS = ("count","sum","keep","any")
STYLES = ("symbol","english","korean")
ORDER = 7801


def prompt(op,names,bounds,style):
    xs,t,w = names
    a,b = bounds
    en = {"count":"Count","sum":"Sum","keep":"Return in input order","any":"Test whether there are any"}
    ko = {"count":"개수를 세 줘","sum":"합을 구해 줘","keep":"입력 순서대로 목록을 반환해 줘","any":"하나라도 있는지 참거짓을 반환해 줘"}
    start = t+"-"+w
    if style=="symbol":
        interval = ("[" if a else "(")+start+", "+t+("]" if b else ")")
        text = f"{en[op]} timestamps in {xs} in the interval {interval}."
    elif style=="english":
        lower = "at or after" if a else "after"
        upper = "at or before" if b else "before"
        text = f"{en[op]} timestamps in {xs} that are {lower} {start} and {upper} {t}."
    else:
        lower = "이상" if a else "초과"
        upper = "이하" if b else "미만"
        text = f"{xs}에서 {start} {lower}이고 {t} {upper}인 시각의 {ko[op]}."
    return dict(request=text,inputs=list(names))


def truth(op,names,bounds,x):
    seq,t,w = [x[k] for k in names]
    a,b = bounds
    selected = [v for v in seq if (t-w+(not a))<=v<=(t-(not b))]
    return {"count":len(selected),"sum":sum(selected),"keep":selected,"any":bool(selected)}[op]


def cases(op,names,bounds):
    checks = [sample(names,ls) for ls in ([-3],[0],[],[-2,-2],[-4,1],[-1,0,-2,-3,1,-1])]
    tests = []
    for t,w in ((0,1),(-1,3),(4,2)):
        for s in ((),(-w,),(-w+1,),(-1,),(0,),(1,),(-w-1,),(-1,-1,0),(1,0,-1,-w,1,-w-1)):
            x = sample(names,s,t,w)
            if x not in tests:
                tests.append(x)
    assert not any(x in checks for x in tests)
    return tuple([[x,truth(op,names,bounds,x)] for x in group] for group in (checks,tests))


def infer(t):
    Replay.value = None
    model = Capture(MODEL,2)
    try:
        _,expr = bench.solve(t,model,0)
    except bench.ERRORS:
        try:
            expr = convert(Replay.value)
        except bench.ERRORS:
            expr = None
    return expr,model.history[0]


def run():
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    todo = list(product(OPS,NAMES,BOUNDS,STYLES))
    random.Random(ORDER).shuffle(todo)
    rows = {}
    with runtime() as (child,ms):
        for op,names,bounds,style in todo:
            expr,h = infer(prompt(op,names,bounds,style))
            checks,tests = cases(op,names,bounds)
            scores = [bool(expr and not bench.score(bench.Program(expr),r)[1])
                      for r in (checks[:2],checks,tests)]
            rows.setdefault((style,op),[]).append([names[0],bounds,*scores,digest(expr) if expr else None,h])
        for (style,op),group in sorted(rows.items()):
            emit(method=style+"_"+op,tested=len(group),missed=sum(not r[4] for r in group),
                 two=sum(r[2] for r in group),six=sum(r[3] for r in group),
                 wrong_two=sum(r[2] and not r[4] for r in group),
                 wrong_six=sum(r[3] and not r[4] for r in group),
                 columns="series,bounds,two,six,additional_test,expression_sha256,usage",rows=group)

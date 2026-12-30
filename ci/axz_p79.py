"""Decompose an existence check into a filtered sequence or count. Fixed template only."""
from itertools import product
import random
import sys
from axz_p78 import BOUNDS,NAMES,STYLES,emit,runtime,bench,digest,infer,prompt,cases


def run():
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    tasks = list(product(NAMES,BOUNDS,STYLES))
    random.Random(7901).shuffle(tasks)
    modes = ["any","explicit","count","keep"]
    rows = {m:[] for m in modes}
    with runtime() as (child,ms):
        for i,(names,bounds,style) in enumerate(tasks):
            checks,tests = cases("any",names,bounds)
            k = i%len(modes)
            for mode in modes[k:]+modes[:k]:
                t = prompt(mode if mode!="explicit" else "any",names,bounds,style)
                if mode=="explicit":
                    t["request"] += (" 참거짓만 반환해 줘. any([조건 for x in 목록]) 형식을 써 줘."
                                      if style=="korean" else " Return a boolean, use any([predicate for x in sequence]).")
                expr,h = infer(t)
                if expr and mode=="count":
                    expr = "("+expr+") > 0"
                if expr and mode=="keep":
                    expr = "len("+expr+") > 0"
                try:
                    plan = bench.Program(expr) if expr else None
                    scores = [bool(plan and not bench.score(plan,group)[1]) for group in (checks,tests)]
                except bench.ERRORS:
                    scores = [False,False]
                rows[mode].append([style,names[0],bounds,*scores,digest(expr) if expr else None,h])
    for mode in modes:
        for style in STYLES:
            group = [x for x in rows[mode] if x[0]==style]
            emit(method=mode+"_"+style,tested=len(group),missed=sum(not x[4] for x in group),
                 accepted=sum(x[3] for x in group),wrong=sum(x[3] and not x[4] for x in group),
                 columns="style,series,bounds,six_checks,additional_test,expression_sha256,usage",rows=group)

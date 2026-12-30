"""Fresh names and paired task decomposition. No execution outside bounded Program."""
from itertools import product
from collections import Counter
import random
import sys
from axz_p78 import BOUNDS,STYLES,emit,runtime,bench,digest,infer,prompt,cases

ALT = [("ticks","until","size"),("events","stop","window"),("samples","t","delta"),
       ("xs","hi","w"),("dates","today","days"),("marks","limit","gap")]


def run():
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    tasks = list(product(ALT,BOUNDS,STYLES))
    random.Random(8001).shuffle(tasks)
    rows = {}
    with runtime() as (child,ms):
        for i,(names,bounds,style) in enumerate(tasks):
            checks,tests = cases("any",names,bounds)
            for op in ["any","count"][::(-1)**i]:
                expr,h = infer(prompt(op,names,bounds,style))
                try:
                    base = bench.Program(expr) if expr else None
                    def match(pairs):
                        for args,y in pairs:
                            val = base.run(args)
                            if op=="count":
                                if type(val) is not int or not 0<=val<=len(args[names[0]]):
                                    return False
                                val = val>0
                            if val is not y:
                                return False
                        return True
                    scores = [bool(base and match(group)) for group in (checks,tests)]
                except bench.ERRORS:
                    scores = [False,False]
                rows.setdefault((op,style),[]).append([names[0],bounds,*scores,digest(expr) if expr else None,h])
        for (op,style),group in sorted(rows.items()):
            emit(method=op+"_"+style,tested=len(group),missed=sum(not x[3] for x in group),
                 accepted=sum(x[2] for x in group),wrong=sum(x[2] and not x[3] for x in group),
                 columns="series,bounds,six_checks,additional_test,expression_sha256,usage",rows=group)

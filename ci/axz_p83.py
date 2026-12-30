"""Compare verification probes while keeping proposal fixed per case."""
from itertools import product
import sys
from axz_p82 import TASKS,NAMES,question,infer,bench,emit,runtime,digest


def run():
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    methods = ("repeat","diverse","cardinality","extended")
    rows = {m:[] for m in methods}
    with runtime() as (child,ms):
        for key,name,lang in product(TASKS,NAMES,("english","korean")):
            _,_,values,check = TASKS[key]
            yes = [x for x in values if check(x)]
            no = [x for x in values if not check(x)]
            a,b = yes[0],no[0]
            old = [[],[a],[b],[b,b],[a,a],[b,a]]
            varied = [[],[a],[b],[yes[-1]],[no[-1]],no+yes]
            extra = [[v] for v in values]+[[],no*2,yes*2,no+yes]
            other = [[x,y,z] for x,y,z in product(values,repeat=3)]
            assert len(other)==512
            assert all(len(x)!=3 for x in old+varied+extra)
            expr,h = infer(question(key,name,lang,"count"))
            plan = bench.Program(expr) if expr else None
            def valid(seq,exact):
                if not plan:
                    return False
                try:
                    v = plan.run({name:seq})
                except bench.ERRORS:
                    return False
                if type(v) is not int or not 0<=v<=len(seq):
                    return False
                truth = sum(check(i) for i in seq)
                return (v==truth) if exact else ((v>0)==(truth>0))
            gates = [all(valid(x,precise) for x in samples) for samples,precise in
                     ((old,False),(varied,False),(varied,True),(extra,True))]
            ok = all(valid(x,False) for x in other)
            for m,gate in zip(methods,gates):
                rows[m].append([key,name,lang,gate,ok,digest(expr) if expr else None])
        for m,group in rows.items():
            emit(method=m,tested=len(group),missed=sum(x[3] and not x[4] for x in group),
                 accepted=sum(x[3] for x in group),lost=sum(not x[3] and x[4] for x in group),
                 passed=sum(x[4] for x in group),budget=12 if m=="extended" else 6,
                 columns="task,variable,language,gate,triples_pass,expression_sha256",rows=group)

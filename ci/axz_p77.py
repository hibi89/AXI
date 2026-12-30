"""Boundary semantics after the public rate-window success. Synthetic data only."""
import sys
from itertools import product
from axi.task import digest
from axz_p64 import MODEL,bench,emit,runtime
from axz_p76 import Capture,Replay,convert

NAMES = [("times","now","width"),("visits","end","duration"),("pings","cutoff","span")]
BOUNDS = list(product((False,True),repeat=2))


def contract(names,bounds):
    xs,t,w = names
    left,right = bounds
    objective = f"Count request timestamps in {xs} in the interval "+("[" if left else "(")
    objective += f"{t}-{w}, {t}"+("]" if right else ")")+"."
    return dict(inputs=list(names),request=objective)


def sample(names,offsets,t=8,w=3):
    return dict(zip(names,([t+v for v in offsets],t,w)))


def reference(args,names,bounds):
    ls,end,width = [args[k] for k in names]
    lo = end-width
    return sum(1 for v in ls if (v>lo or bounds[0] and v==lo) and
               (v<end or bounds[1] and v==end))


def suite(names,bounds):
    for end,w in ((0,1),(10,4),(-2,2)):
        for n in range(4):
            for offsets in product((-w-1,-w,1-w,0,1),repeat=n):
                x = sample(names,offsets,end,w)
                yield x,reference(x,names,bounds)


def family(names):
    ls,t,w = names
    for a,b in product(("<","<="),repeat=2):
        yield f"len([z for z in {ls} if {t}-{w}{a}z and z{b}{t}])"


def challenge(names,bounds):
    return [[x,reference(x,names,bounds)] for x in
            (sample(names,[-3]),sample(names,[0]))]


def select(names,pairs):
    candidates = [e for e in family(names) if not bench.score(bench.Program(e),pairs)[1]]
    assert len(candidates)==1
    return candidates[0]


def model_form(names,bounds):
    Replay.value = None
    model = Capture(MODEL,2)
    try:
        _,expr = bench.solve(contract(names,bounds),model,0)
        return expr
    except bench.ERRORS:
        try:
            return convert(Replay.value)
        except bench.ERRORS:
            return None


def assess(expr,names,bounds):
    rows = list(suite(names,bounds))
    data = {digest(x):(x,y) for x,y in rows}
    seen = {digest(x) for x,y in challenge(names,bounds)}
    assert seen.isdisjoint(data)
    if expr is None:
        return len(data),len(data),None
    n,errors = bench.score(bench.Program(expr),list(data.values()))
    return len(data),len(errors),digest(expr)


def run():
    result = []
    for names,bounds in product(NAMES,BOUNDS):
        chosen = select(names,challenge(names,bounds))
        result.append(assess(chosen,names,bounds))
    emit(method="two_answers",tested=len(result),missed=sum(bool(x[1]) for x in result),
         probes_total=sum(x[0] for x in result),rows=result)
    assert all(x[1]==0 for x in result)
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    with runtime() as (child,ms):
        rows = []
        for names,bounds in product(NAMES,BOUNDS):
            expr = model_form(names,bounds)
            n,k,h = assess(expr,names,bounds)
            gate = bool(expr and not bench.score(bench.Program(expr),challenge(names,bounds))[1])
            rows.append([names[0],list(bounds),n,k,h,gate])
        emit(method="model",tested=len(rows),missed=sum(bool(r[3]) for r in rows),
             probes_total=sum(r[2] for r in rows),probe_misses=sum(r[3] for r in rows),
             accepted=sum(r[-1] for r in rows),false_accept=sum(r[-1] and r[3]>0 for r in rows),
             columns="series,[lower included,upper included],total,wrong,expression_sha256,gate",rows=rows)

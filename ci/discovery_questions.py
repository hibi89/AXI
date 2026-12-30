"""Ask about disagreeing candidates. Values come only from a supplied input pool."""
from collections import Counter
from axi.backend40 import Program,ERRORS
from axi.task import canonical


def predict(program,x):
    try:
        return canonical(program.run(x))
    except ERRORS:
        return None


def split(programs,x):
    counts = Counter(predict(p,x) for p in programs)
    n = len(programs)
    return n*n-sum(k*k for k in counts.values()),len(counts)


def ask(candidates,inputs):
    if len(candidates)<2 or not inputs:
        return None
    plans = [Program(expr) for expr in candidates]
    ranks = [(split(plans,x),-len(canonical(x)),-i) for i,x in enumerate(inputs)]
    best,_,j = max(ranks)
    return -j if best[0] else None


def refine(exprs,inputs,answer,limit,method):
    pool = list(inputs)
    candidates = list(exprs)
    asked = []
    while candidates and pool and len(asked)<limit:
        if method=="split":
            target = ask(candidates,pool)
        elif method=="random":
            target = 0
        elif method=="short":
            target = min(range(len(pool)),key=lambda i:len(canonical(pool[i])))
        else:
            raise ValueError("method")
        if target is None:
            break
        x = pool.pop(target)
        y = answer(x)
        asked.append([x,y])
        candidates = [e for e in candidates if predict(Program(e),x)==canonical(y)]
    return candidates,asked

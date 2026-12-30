"""Small hand-designed hypothesis library for ten public development schemas.
No task IDs, evaluator answers or model text enter generate(). This is targeted.
"""
from itertools import permutations,product
from time import monotonic
from axi.task import digest
from axi import backend40 as bench
from axz_p64 import dataset,emit
from axz_p66 import disjoint


def generate(checks):
    sample = checks[0][0]
    kinds = lambda k:sorted(name for name,v in sample.items() if type(v) is k)
    nums,lists,objs,strings,flags = map(kinds,(int,list,dict,str,bool))
    tags = sorted({v for _,v in checks if type(v) is str})
    codes = sorted({v for _,v in checks if type(v) is int})
    for a,b in permutations(nums,2):
        for op,op2 in product(("<","<="),repeat=2):
            yield f"{a}-{b} if 0{op}{b}{op2}{a} else None"
        for x,y,z in permutations(tags,3):
            yield f"{x!r} if {a}<{b} else {y!r} if {a}=={b} else {z!r}"
        for u,v in permutations(objs,2):
            for op in ("==","!="):
                yield f"merge({u},{v}) if {a}{op}{b} else None"
    for a,b,c in permutations(nums,3):
        for x,y,z in permutations(tags,3):
            for op in ("<","<="):
                yield f"{x!r} if {a}<0 else {y!r} if {b}+{a}{op}{c} else {z!r}"
        for d in flags:
            for op,op2,neg in product(("<","<="),("<","<="),("not ","")):
                yield f"{neg}{d} and {a}{op}{b} and {b}{op2}{c}"
    for seq in lists:
        for text in strings:
            for value in (text,f"lower({text})",f"strip({text})",f"lower(strip({text}))"):
                for x,y in permutations(codes,2):
                    yield f"{x} if {value} in {seq} else {y}"
        for obj in objs:
            for pred in (f"x not in {obj}",f"not get({obj},x)",f"get({obj},x)==None"):
                yield f"[x for x in {seq} if {pred}]"
        values = [x for row,_ in checks for x in row[seq]]
        if values and all(type(v) is dict for v in values):
            names = sorted(set.intersection(*(set(v) for v in values)))
            for a in names:
                yield f"sum([x[{a!r}] for x in {seq}])"
            for a,b in permutations(names,2):
                for op in ("*","+","-"):
                    yield f"sum([x[{a!r}]{op}x[{b!r}] for x in {seq}])"
        elif values and all(type(v) is int for v in values):
            for op in ("<",">","!="):
                for f in ("x","-x","abs(x)"):
                    yield f"sum([{f} for x in {seq} if x{op}0])"
    for obj in objs:
        for key in strings:
            for default in nums:
                yield f"get({obj},{key},{default})"
                yield f"get({obj},{key}) or {default}"


def fit(checks):
    raw = sorted(set(generate(checks)),key=lambda e:(len(e),e))
    assert len(raw)<=512
    valid = [e for e in raw if not bench.score(bench.Program(e),checks)[1]]
    return raw,valid


def run():
    tasks,oracle,a,b = dataset()
    checks = disjoint(tasks,oracle)
    for mode in ("first","all","unique"):
        started = monotonic()
        selected = {}
        for key,rows in checks.items():
            pool,valid = fit(rows[:1] if mode=="first" else rows)
            expr = valid[0] if valid and (mode!="unique" or len(valid)==1) else None
            selected[key] = (len(pool),len(valid),expr)
        ms = round((monotonic()-started)*1000,2)
        detail = []
        for key,(n,k,expr) in selected.items():
            status = "HOLD" if not expr else "FAIL" if bench.score(bench.Program(expr),oracle[key])[1] else "PASS"
            detail.append([key,n,k,status,digest(expr) if expr else None])
        emit(method=mode,tested=len(detail),missed=sum(x[3]!="PASS" for x in detail),
             wrong=sum(x[3]=="FAIL" for x in detail),held=sum(x[3]=="HOLD" for x in detail),
             columns="id,total,fit,status,expression_sha256",rows=detail,fit_ms=ms)

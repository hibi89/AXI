"""Vary 48 pools and exhaustively recheck the selected expressions in the declared finite domain."""
from random import Random
from itertools import product
from collections import Counter
from axz_p113 import properties,transfer,checked,digest,search,emit
from discovery_algebra import enumerate_plans,eligible
from discovery_votes import observe,resolve,predict,Program,canonical

POLICIES = ("weighted","distinct","challenge","random","distinct_safe","challenge_safe")


def source():
    for group,fn in (("properties",properties),("transfer",transfer)):
        packets,judge = checked(group)
        for (key,t),definition in zip(packets,fn()):
            if not eligible(t):
                continue
            assert key==definition[0]
            domain = [dict(zip(t["inputs"],vs)) for vs in product(*definition[-2])]
            blocks = {digest(x) for x,y in t["examples"]+judge[key]}
            pool = [x for x in domain if digest(x) not in blocks]
            candidates = [e for k,e in search(t,True)[1]]+enumerate_plans(t)[0]
            def answer(x,f=definition[-1],names=t["inputs"]):
                return f(*(x[k] for k in names))
            yield key,domain,pool,candidates,answer


def all_correct(expr,domain,answer):
    p = Program(expr)
    for x in domain:
        if predict(p,x)!=canonical(answer(x)):
            return False
    return True


def run():
    results = {(m,q):Counter() for m in POLICIES for q in (1,2,3,4)}
    targets = {}
    for key,domain,pool,exprs,answer in source():
        passed = {}
        targets[key] = [len(domain),len(exprs)]
        for s in range(48):
            xs = Random(11601+s).sample(pool,32)
            matrix = observe(exprs,xs)
            for (m,q),r in results.items():
                idx,asked,classes = resolve(matrix,m,lambda i:answer(xs[i]),q)
                r["queries"]+=len(asked)
                if idx is None:
                    r["held"]+=1
                else:
                    if idx not in passed:
                        passed[idx] = all_correct(exprs[idx],domain,answer)
                    if passed[idx]:
                        r["pass"]+=1
                    else:
                        r["wrong"]+=1
                        r[key]+=1
    emit(method="domains",tested=len(targets),missed=0,sizes=targets)
    for (m,q),r in results.items():
        assert r["pass"]+r["wrong"]+r["held"]==48*len(targets)
        emit(method=m+str(q),tested=48*len(targets),missed=r["wrong"],held=r["held"],
             passed=r["pass"],queries=r["queries"],failures={k:r[k] for k in targets if r[k]})

"""Exhaustive finite recheck of candidate ambiguity. Equality only on these rows."""
from itertools import product
from axz_p69 import fit
from axz_p66 import examples
from axz_p64 import emit
from axi.expression import Program
from axi.task import digest,canonical


def cases():
    numbers = (-2,-1,0,1,2)
    for a,b in product(numbers,repeat=2):
        for rec,patch in product(({},{"a":1},{"a":0,"c":2},{"a":None},{"z":0}),repeat=2):
            yield "version-patch",dict(expected=a,revision=b,record=rec,patch=patch),rec|patch if a==b else None
        out = "short" if b<a else "over" if b>a else "exact"
        yield "payment-kind",dict(due=a,paid=b),out
    for n in range(3):
        for vals in product(range(3),repeat=2*n):
            lines = [dict(qty=vals[i],price=vals[i+1]) for i in range(0,len(vals),2)]
            yield "invoice",dict(lines=lines),sum(z["qty"]*z["price"] for z in lines)
    for n in range(6):
        for vals in product(numbers,repeat=n):
            yield "refund",dict(ledger=list(vals)),sum(abs(v) for v in vals if v<0)


def run():
    checks = examples()
    ambiguous = {k:exprs for k,r in checks.items() if len(exprs:=fit(r)[1])>1}
    universe = list(cases())
    assert set(ambiguous)=={k for k,x,y in universe}
    for key,exprs in ambiguous.items():
        domain = [(x,y) for k,x,y in universe if k==key]
        assert len({digest(x) for x,y in domain})==len(domain)
        seen = {digest(x) for x,y in checks[key]}
        overlap = [x for x,y in domain if digest(x) in seen]
        duplicates = {"invoice":[dict(lines=[dict(qty=1,price=1)]*2)],"refund":[dict(ledger=[0,0,0])]}
        assert overlap==duplicates.get(key,[])
        programs = [Program(e) for e in exprs]
        wrong = [0]*len(programs)
        conflicts = 0
        for x,y in domain:
            preds = [canonical(p.run(x)) for p in programs]
            for i,v in enumerate(preds):
                wrong[i] += v!=canonical(y)
            conflicts += len(set(preds))!=1
        emit(method=key,tested=len(domain),missed=conflicts,errors=wrong,overlap=len(overlap),fresh=len(domain)-len(overlap),domain=digest(domain),
             candidates=list(map(digest,exprs)))
        assert not conflicts and not any(wrong)

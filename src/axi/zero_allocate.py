"""Opt-in two-resource allocation checker. Requires trusted consumption vectors."""
from functools import lru_cache
from itertools import product, combinations
from .expression import Program
from .zero_selfcheck import screen


def microcases(fields, recipes):
    if len(fields)!=2 or not 1<=len(recipes)<=8:
        raise ValueError("two resources")
    for d in fields.values():
        if not (len(d)==2 and d[0]==0 and d[1]>=10):
            raise ValueError("requires 0..10")
    if any(len(r)!=2 or any(type(i) is not int or not 1<=i<=5 for i in r) for r in recipes):
        raise ValueError("positive costs")
    @lru_cache(None)
    def best(a,b):
        return max((1+best(a-i,b-j) for i,j in recipes if i<=a and j<=b),default=0)
    return [(dict(zip(fields,(a,b))),best(a,b)) for a,b in product(range(11),repeat=2)]


def synthesize(previous, fields, cases, probes):
    # Enumerate generic resource bounds. Recipes are not visible in this search.
    if not previous:
        return previous,dict(action="no_source")
    original=Program(previous)
    conflicts=[(x,y,original.run(x)) for x,y in cases if original.run(x)!=y]
    if not conflicts:
        return previous,dict(action="consistent")
    a,b=fields
    atoms=[f"({s}) // {k}" for s in (a,b,a+" + "+b) for k in range(1,11)]
    train=[(x,y) for x,y in cases if max(x.values())<7]
    targets=tuple(y for x,y in train)
    def vector(atom):
        p=Program(atom)
        return tuple(p.run(x) for x,y in train)
    values={s:vector(s) for s in atoms}
    matches=[]
    for size in range(1,4):
        for combo in combinations(atoms,size):
            if all(min(v)==y for v,y in zip(zip(*(values[t] for t in combo)),targets)):
                matches.append(combo[0] if size==1 else "min("+", ".join(combo)+")")
        if matches:
            break
    audit=dict(action="hold",conflicts=len(conflicts),witness=list(conflicts[0]),matches=len(matches))
    if len(matches)==1:
        source=matches[0]
        p=Program(source)
        if all(p.run(x)==y for x,y in cases) and screen(source,probes,"count")[0]:
            audit["action"]="synthesized"
            return source,audit
    return None,audit

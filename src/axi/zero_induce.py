"""Infer a candidate from finite observations only. No task, rule, model or solver imports.

These are proposals, never permissions or proofs. Every operational output must
still pass the domain's numerical certificate against its current input.
"""
from functools import lru_cache
from itertools import permutations


@lru_cache(None)
def pool(n):
    """A bounded language of integer quotients, offsets and overlapping clocks."""
    if n not in (2,3):
        return ()
    letters="abc"[:n]
    rules=set()
    for order in permutations(letters):
        x,y=order[:2]
        for op in ("+","-","*","%","//"):
            rules.add(f"{x} {op} {y}")
        rules.update((f"(-{x}) % {y}",f"min({x}, {y})",f"max({x}, {y})"))
        divisions=[f"{x} // {y}",f"({x} + {y} - 1) // {y}"]
        offsets=["1"]
        if n==3:
            z=order[2]
            offsets.append(z)
            rules.update((f"min({x}, {y}, {z})",f"max({x}, {y}, {z})",f"{x} + {y} + {z}"))
            for op in ("+","-"):
                divisions.extend((f"({x} {op} {z}) // {y}",f"{x} // ({y} {op} {z})",
                                  f"({x} {op} {z}) // ({y} {op} {z})"))
            for numerator in (x,z):
                rules.add(f"{numerator} % ({y} + {x})")
            if x<y:
                joint=f"{z} // lcm({x}, {y})"
                rules.add(joint)
                for op in ("+","-"):
                    both=f"{z} // {x} {op} {z} // {y}"
                    rules.add(both)
                    for sign in ("+","-"):
                        for c in (1,2):
                            tail=joint if c==1 else "2 * ("+joint+")"
                            rules.add(both+" "+sign+" "+tail)
        for q in divisions:
            rules.add(q)
            rules.add(f"max(0, {q})")
            for offset in offsets:
                rules.add(f"{q} + {offset}")
                rules.add(f"{q} - {offset}")
                rules.add(f"max(0, {q} - {offset})")
    return tuple(sorted(rules,key=lambda s:(len(s),s)))


def projections(n,examples):
    """Discover tight subset capacities without seeing source labels or constraints."""
    positive=[(x,y) for x,y in examples if y>0]
    if not positive:
        return None
    uncovered=set(range(len(examples)))
    candidates=[]
    for mask in range(1,1<<n):
        ids=[i for i in range(n) if mask & (1<<i)]
        def total(x):
            return sum(x[i] for i in ids)
        # floor(s/d) >= y > 0 implies d <= floor(s/y).
        cost=min(total(x)//y for x,y in positive)
        if cost==0:
            continue
        tight={i for i,(x,y) in enumerate(examples) if total(x)//cost==y}
        if tight:
            label=" + ".join("abcdefgh"[i] for i in ids)
            if len(ids)>1:
                label="("+label+")"
            if cost>1:
                label+=" // "+str(cost)
            candidates.append((mask,label,tight))
    chosen=[]
    while uncovered:
        if not candidates or len(chosen)>=16:
            return None
        mask,label,hits=max(candidates,key=lambda row:(len(row[2]&uncovered),-len(row[1]),-row[0]))
        if not hits & uncovered:
            return None
        chosen.append((mask,label))
        uncovered-=hits
    labels=[s for k,s in sorted(chosen)]
    return labels[0] if len(labels)==1 else "min("+", ".join(labels)+")"


def discover(examples,compile_one):
    """Only simulated pairs and an arithmetic interpreter cross this boundary."""
    samples=list(examples or ())
    train=[pair for i,pair in enumerate(samples) if i%5!=2]
    audit=[pair for i,pair in enumerate(samples) if i%5==2]
    info=dict(status="insufficient",training=len(train),validation=len(audit),examined=0,
              counterexamples=0,formula=None,method=None)
    if len(audit)<4 or len({value for x,value in train})<2:
        return info
    n=len(train[0][0])
    basis=projections(n,train)
    options=([basis] if basis else [])+list(pool(n))
    # Whenever a candidate fails, retain that counterexample for the next one.
    probes=[]
    seen=set()
    for raw in options:
        if raw in seen:
            continue
        seen.add(raw)
        info["examined"]+=1
        try:
            run=compile_one(raw,n)
        except (ValueError,SyntaxError,RecursionError,TypeError):
            continue
        def wrong(pair):
            x,y=pair
            try:
                v=run(x)
                return type(v) is not int or v!=y
            except (ValueError,KeyError,ArithmeticError,RecursionError,TypeError):
                return True
        if any(wrong(train[i]) for i in probes):
            continue
        failure=next((i for i,pair in enumerate(train) if wrong(pair)),None)
        if failure is not None:
            probes.append(failure)
            info["counterexamples"]=len(probes)
            continue
        info["method"]="projection" if raw==basis else "arithmetic"
        if any(wrong(pair) for pair in audit):
            info["status"]="validation_rejected"
            return info
        info.update(status="validated_samples",formula=raw)
        return info
    info["status"]="no_match"
    return info

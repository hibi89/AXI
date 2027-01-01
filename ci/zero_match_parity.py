"""Exercise the exact browser solver against an independent list of admissible matchings."""
from itertools import permutations,combinations
from pathlib import Path
import random,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from zero_work_parity import compare,web_engine
from axi.zero_work import answer,verify
from speed_r008 import emit
from zero_match_cases import SAMPLES,UNSURE,UNSUPPORTED
from collections import Counter


def generated():
    rng=random.Random("r064/rosters")
    counts=Counter()
    for q,goal in SAMPLES:
        pairs=list(goal.values())
        for p in (None,{},{"pairs":goal},{"pairs":dict(zip(goal,pairs[::-1]))}):
            got=answer(q,draft=p)
            assert got.get("value")==goal,(q,got)
            yield q,None,p
    for q in UNSURE+UNSUPPORTED:
        yield q,None,None
    for t in range(140):
        n=3+t%4
        slots=["P"+str(i+t*10) for i in range(n)]
        items=["X"+str(i+t*12) for i in range(n)]
        rng.shuffle(slots)
        rng.shuffle(items)
        roster="명단은 "+", ".join(slots)+". 후보는 "+", ".join(items)+". 일대일로 연결해 줘. "
        truth=list(permutations(items))
        assignment=rng.choice(truth)
        conditions=[]
        if t%4==0:
            for i in range(n-1):
                conditions.append((i,True,[assignment[i]]))
        else:
            for _ in range(rng.randint(1,2*n)):
                i=rng.randrange(n)
                mode=rng.randrange(4)
                yes=mode<2
                choices=rng.sample(items,2 if mode==1 else 1)
                conditions.append((i,yes,choices))
        rng.shuffle(conditions)
        texts=[]
        for i,yes,choices in conditions:
            a,b=slots[i],choices[0]
            if len(choices)==2:
                texts.append(f"{a}는 {b} 또는 {choices[1]} 중 하나를 맡아.")
            else:
                if rng.randrange(2):
                    a,b=b,a
                texts.append(f"{a}는 {b} 담당"+("이야." if yes else "이 아니야."))
        q=roster+" ".join(texts)
        def ok(p,c):
            i,yes,names=conditions[c]
            return (p[i] in names)==yes
        def solutions(indices):
            return {v for v in truth if all(ok(v,j) for j in indices)}
        valid=solutions(range(len(texts)))
        digest={"pairs":dict(zip(slots,rng.choice(truth)))}
        got=answer(q,draft=digest)
        assert "audit" in got,(q,got)
        a=got["audit"]
        assert verify(q,None,got,draft=digest)
        assert a["remaining"]==a["graph"]["size"]==len(valid)
        assert a["checks"]==len(truth)
        seen=[]
        for step in a["steps"]:
            idx=step["clause"]-1
            example=tuple(step["order"])
            assert not ok(example,idx) and all(ok(example,j) for j in seen)
            seen.append(idx)
            assert len(solutions(seen))==step["left"]
            counts["steps"]+=1
        assert solutions(seen)==valid
        if len(valid)==1:
            counts["unique"]+=1
            assert got.get("value")==dict(zip(slots,next(iter(valid))))
        elif not valid:
            counts["impossible"]+=1
            assert got.get("reason")=="impossible"
            core={v-1 for v in a["conflict"]}
            assert not solutions(core) and all(solutions(core-{j}) for j in core)
            d=a["graph"]["deficit"]
            allowed=set()
            for x in d["slots"]:
                for y in items:
                    # Every individual condition must be compatible with the
                    # given edge in *some* permutation, including inverse clues.
                    if all(any(p[slots.index(x)]==y and ok(p,j) for p in truth)
                           for j in range(len(conditions))):
                        allowed.add(y)
            assert allowed==set(d["choices"]) and len(allowed)<len(d["slots"]),(q,d,allowed)
        else:
            counts["multiple"]+=1
            assert got.get("reason")=="multiple"
            costs=[max(k,len(valid)-k) for i in range(n) for y in items if (k:=sum(v[i]==y for v in valid))]
            assert max(e["remaining"] for e in a["ask"])==min(costs)
            for item in a["ask"]:
                s,v,yes=item["slot"],item["item"],item["accept"]
                options=[p for p in valid if (p[slots.index(s)]==v)==yes]
                assert tuple(item["example"]) in options
                assert item["remaining"]==len(options)
                new=q+" "+s+"는 "+v+(" 담당이야." if yes else " 담당이 아니야.")
                small=answer(new)
                assert small["audit"]["remaining"]==len(options)
                yield new,None,None
        yield q,None,digest
    emit("match_test",generated=140,counts=counts)
    assert all(counts[k] for k in ("unique","multiple","impossible"))


if __name__=="__main__":
    assert __debug__
    compare(generated(),web_engine())

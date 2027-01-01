"""Prove which clarification has the smallest worst case; compare full language certificates."""
import sys,json
from collections import Counter
from pathlib import Path
from itertools import combinations,permutations
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero_work import answer,verify
from zero_work_parity import compare,web_engine
from order_grade_r062 import reconstruct,verify_trace
from speed_r008 import emit


def check_question(q,result,valid):
    assert len(valid)>1
    options=result["audit"]["ask"]
    assert result["reason"]=="multiple" and len(options)==2
    def cost(x,y):
        keep=sum(order.index(x)<order.index(y) for order in valid)
        return max(keep,len(valid)-keep)
    oracle=min(cost(a,b) for a,b in combinations(next(iter(valid)),2))
    assert max(o["remaining"] for o in options)==oracle
    assert sum(o["remaining"] for o in options)==len(valid)
    for item in options:
        x,y=item["first"],item["second"]
        subset={p for p in valid if p.index(x)<p.index(y)}
        assert len(subset)==item["remaining"] and tuple(item["example"]) in subset
        question=q+" "+x+"이 "+y+"보다 먼저야."
        follow=answer(question)
        assert follow["audit"]["remaining"]==len(subset),(q,item,follow)
        assert all(tuple(p) in subset for p in follow["audit"]["examples"])
        assert verify(question,None,follow)
        yield question,None,None


def audited():
    raw=ROOT/"reports"/"53168141028"/"linux.jsonl"
    cases=[r["result"] for r in map(json.loads,raw.read_bytes().splitlines()) if r["case"]=="order_prediction"]
    counts=Counter()
    for rec in cases:
        q=rec["q"]
        outcomes,valid=reconstruct(rec["name"])
        for proposal in [rec["call"]["reply"],None]:
            result=answer(q,draft=proposal)
            faults=verify_trace(result,outcomes,valid)
            if faults:
                emit("order_mismatch",name=rec["name"],errors=faults,receipt=result)
            assert not faults,rec["name"]
            if len(valid)==1 and tuple(result.get("value",[])) in valid:
                counts["solved"]+=1
            elif len(valid)!=1 and "audit" in result:
                counts["proof"]+=1
            elif result["status"]=="HOLD":
                counts["hold"]+=1
                if not proposal:
                    emit("miss",name=rec["name"],reason=result["reason"],q=q)
            else:
                raise AssertionError(rec["name"])
            assert result["status"]=="HOLD" or verify(q,None,result,draft=proposal)
            yield q,None,proposal
            if len(valid)>1 and "audit" in result:
                yield from check_question(q,result,valid)
    emit("order_active",cases=len(cases),variants=2,counts=counts)
    if "--strict" in sys.argv:
        assert counts==dict(solved=40,proof=16)


def explore():
    from random import Random
    r=Random(63171)
    seen=0
    for i in range(90):
        names=list("AJRXKD"[:i%4+3])
        r.shuffle(names)
        conditions=r.sample(list(combinations(names,2)),1+i%3 if len(names)>3 else 1)
        q="단계는 "+", ".join(sorted(names))+". "+" ".join(a+"는 "+b+"보다 먼저야." for a,b in conditions)+" 순서는?"
        valid={p for p in permutations(names) if all(p.index(a)<p.index(b) for a,b in conditions)}
        result=answer(q)
        assert result["audit"]["remaining"]==len(valid)
        yield q,None,None
        if len(valid)>1:
            yield from check_question(q,result,valid)
            seen+=1
    emit("question_tests",problems=90,branch_tests=2*seen)
    assert seen>=70


if __name__=="__main__":
    assert __debug__
    sys.path.insert(0,str(ROOT/"tests"))
    from test_zero_work_clarify import DATA,POS,NEG,ORDER_NEG
    more=[(q,DATA,None) for q,_ in POS]+[(q,DATA,None) for q in NEG]+[(q,None,None) for q in ORDER_NEG]
    compare(list(audited())+list(explore())+more,web_engine())

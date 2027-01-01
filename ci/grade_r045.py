"""Independent R045 stage evaluator. Only this process has reference answers."""
import json
import os
import sys
from pathlib import Path
from collections import Counter
from hashlib import sha256

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from speed_r045 import scenarios,ZIP


def check(ops,initial):
    n=initial
    for op,b,*other in ops:
        if op=="포장":
            n=len(range(0,n,b))
        elif op=="화면":
            c,=other
            if n:
                n=1+len(range(b,n,b-c))
        elif op=="근무":
            rest,=other
            n=sum(min(b,n-first) for first in range(0,n,b+rest))
        elif op=="대기":
            n=next(i for i in range(b) if (n+i)%b==0)
        elif op=="회전":
            start,=other
            marker=list(range(b))
            n=(marker[start:]+marker[:start])[n%b]
        elif op=="대진":
            size=1
            rounds=0
            while size<n:
                size*=b
                rounds+=1
            n=rounds
        else:
            assert op=="보충"
            add,days=other
            for _ in range(days):
                n-=min(n,b)
                n+=add
    return n


def main():
    assert __debug__
    raw=(Path(os.environ["RUNNER_TEMP"])/"axi-r045.json").read_bytes()
    assert sha256(raw).hexdigest()==sys.argv[1]
    rows=json.loads(raw)
    total=Counter()
    by_length=Counter()
    profiles=Counter()
    for i,((ops,q,inputs),row) in enumerate(zip(scenarios(),rows,strict=True)):
        assert i==row["index"] and inputs==row["inputs"] and q==row["question"]
        answers=[check(ops,n) for n in inputs]
        total["variable"]+=int(len(set(answers))>1)
        predicted=row["learned"]
        hypothesis=row["hypothesis"]
        before="".join("H" if p is None else "C" if p==k else "W"
                       for p,k in zip(predicted,answers,strict=True))
        after="".join("C" if y==k else "W" for y,k in zip(row["values"],answers,strict=True))
        switches=Counter(row["methods"])
        assert (before.count("C"),before.count("W"),before.count("H"))==(
            switches["periodic"],switches["rejected"],switches["original"]) or "W" in after
        profiles[hypothesis["status"]]+=1
        by_length[len(ops)]+=1
        for label,state in (("before",before),("after",after)):
            for code in "CWH":
                total[label+code]+=state.count(code)
            total[label+"Solved"]+=int(state=="C"*32)
        failed=before.find("W")
        example=None if failed<0 else [inputs[failed],predicted[failed],answers[failed]]
        print("R001 "+json.dumps(dict(case="transfer",index=i,question=q,before=before,after=after,
                                       hypothesis=hypothesis,example=example),sort_keys=True))
    print("R001 "+json.dumps(dict(case="complete",sha=sys.argv[1],zip=ZIP,os=sys.platform,
        tasks=len(rows),profile=profiles,lengths=by_length,**total),sort_keys=True))
    assert len(rows)==256 and total["afterC"]==8192 and not total["afterW"]


if __name__=="__main__":
    main()

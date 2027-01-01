"""Generate hypothetical business flags after the grammar has been written."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci"),str(ROOT/"tests")]
from test_zero_work_policy import EXAMPLES,RISK
from axi.zero_work import answer,verify
from zero_policy_checker import check_proof
from speed_r008 import emit
from itertools import product
from collections import Counter
import random

WORDS="조회표 인증서 접수증 방명록 우산 입장표 스탬프 책갈피 종이띠 봉인".split()


def random_cases():
    rng=random.Random(4466)
    for trial in range(240):
        n=2+trial%5
        if trial in (49,149):n=10
        names=rng.sample(WORDS,n)
        topics=[name+("이" if (ord(name[-1])-44032)%28 else "가") for name in names]
        formal=[name+" 있다" for name in topics]
        def sign(i):
            return (i,rng.choice([False,True]))
        def text(v):
            return topics[v[0]]+(" 있" if v[1] else " 없")
        def satisfied(values,v):
            return values[v[0]]==v[1]
        clauses=[]
        for i in range(n-1):
            clauses.append(([sign(i)],False,sign(i+1)))
        for _ in range(rng.randrange(4)):
            size=rng.randint(1,min(n-1,3))
            from_to=rng.sample(range(n),size+1)
            clauses.append(([sign(v) for v in from_to[:-1]],rng.choice([False,True]),sign(from_to[-1])))
        for _ in range(rng.randrange(4)):
            clauses.append(([],False,sign(rng.randrange(n))))
        rng.shuffle(clauses)
        request=[]
        for conditions,either,outcome in clauses:
            prefix=("거나 " if either else "고 ").join(map(text,conditions))+"으면 " if conditions else ""
            request.append(prefix+text(outcome)+rng.choice(["다.","어요.","습니다."]))
        q=sign(rng.randrange(n))
        request.append(text(q)+rng.choice(["나요?","어?","습니까?","는가?"]))
        def truth(*w):
            return [(not (any if either else all)(satisfied(w,c) for c in conds)) or satisfied(w,out)
                    for conds,either,out in clauses]
        def ask(*w):return satisfied(w,q)
        yield " ".join(request),formal,truth,ask


if __name__=="__main__":
    tests=[(q,None,None) for q in [v for v,_ in EXAMPLES]+RISK]
    counts=Counter()
    steps=0
    required=0
    for i,(q,names,truth,ask) in enumerate(random_cases()):
        labels={ask(*w) for w in product((False,True),repeat=len(names)) if all(truth(*w))}
        gold={(): "CONFLICT",(False,True):"UNKNOWN",(False,):"NO",(True,):"YES"}[tuple(sorted(labels))]
        proposal={"verdict":["YES","NO","UNKNOWN","CONFLICT"][i%4]}
        got=answer(q,draft=proposal)
        try:
            assert verify(q,None,got,draft=proposal)
            a,b=check_proof(got,names,truth,ask,gold)
        except Exception:
            emit("policy_failure",i=i,q=q,expected=gold,output=str(got)[:400])
            raise
        steps+=a
        required+=b
        tests.extend([(q,None,proposal),(q,None,None)])
        counts[gold]+=1
    emit("policy_check",tasks=sum(counts.values()),counts=counts,steps=steps,necessity=required)
    if "--native" not in sys.argv:
        from zero_work_parity import compare,web_engine
        compare(tests,web_engine())

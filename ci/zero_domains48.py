"""Frozen workload generator, without answer functions."""
from random import Random
from speed_r045 import scenarios
from zero_domains44 import TEMPLATES


def workloads():
    rng=Random(18820431)
    former={q.split(" | ",1)[1] for _,q,_ in scenarios()}
    former.update(q.split(" | ",1)[1] for q in TEMPLATES.values())
    former.update(("화면 8 1 | 포장 4 | 대진 2","포장 3 | 포장 2","근무 3 4 | 대기 5",
                   "포장 1000000 | 포장 5000"))
    r=rng.randint
    for index in range(384):
        group="mixed" if index<256 else "delayed"
        while True:
            if group=="mixed":
                operations=[]
                for _ in range(2+index%5):
                    k=r(3,70)
                    operations.append(rng.choice([
                        ("포장",r(2,100)), ("대기",r(3,90)),
                        ("근무",r(2,21),r(1,14)), ("대진",r(2,10)),
                        ("회전",k,r(0,k-1)), ("화면",k,r(0,k-1)),
                        ("보충",r(1,30),r(0,25),r(1,30)),
                    ]))
            else:
                width=r(14,61)
                initial=rng.choice([("화면",width,r(0,width-6)),("포장",width)])
                operations=[initial,("대기",r(25,120)),("포장",r(121,210))]
            spec=" | ".join(" ".join(map(str,v)) for v in operations)
            if spec not in former:
                former.add(spec)
                break
        yield group,operations,"흐름: 31 | "+spec


def quantities(index,exclude):
    rng=Random("AX-ZERO/evaluate/48/"+str(index))
    cases=[]
    while len(cases)<64:
        n=rng.randint(1205,124500)
        if n not in exclude and n not in cases:
            cases.append(n)
    return cases

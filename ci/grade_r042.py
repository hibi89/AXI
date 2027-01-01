"""Post-freeze reference. Expanded item matching, enumerated alternatives and direct simulation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import os
import json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from zero_domains42 import ALL,KITS,DIRECT,rows
from speed_r042 import archive,solve,ZIP

SLOTS={
    "routing":["ab","bc","bc","cd","da","da"],
    "ceramic":["ab","ab","ac","ac","bc","bc"],
    "delegation":["a","a","bcd","bcd","bcd","bd","bd","c"],
    "fabrication":["ab","ab","ac","ac","ad","a","a"],
    "garden":["ab","cd","cd","cd","bd","c","c"],
}
ALTERNATIVES={
    "restoration":((2,2,0,1),(1,0,3,2)),
    "sailing":((2,1,2,0),(1,4,0,1)),
    "lighting":((6,1,0),(1,1,3)),
}


def matching(slots,x):
    # Materialize each individual item. Add one position at a time and try
    # augmenting paths over the assigned items. Stop at the first failed slot.
    available={}
    for choices in slots:
        available[choices]=[(i,j) for i in choices for j in range(x[ord(i)-97])]
    assigned={}
    def fill(slot,seen):
        for item in available[slot]:
            if item not in seen:
                seen.add(item)
                if item not in assigned or fill(assigned[item],seen):
                    assigned[item]=slot
                    return True
        return False
    count=0
    while all(fill(s,set()) for s in slots):
        count+=1
    return count


def expected(name,x):
    if name in SLOTS:
        return matching(SLOTS[name],x)
    if name in ALTERNATIVES:
        a,b=ALTERNATIVES[name]
        cap=sum(x)//min(sum(a),sum(b))
        return max(i+j for i in range(cap+1) for j in range(cap-i+1)
                   if all(left*i+right*j<=v for left,right,v in zip(a,b,x,strict=True)))
    a=x[0]
    if name=="shuttle":
        return next(d for d in range(x[1]) if (d+a)%x[1]==0)
    if name=="gallery":
        pages=1
        unseen=a-x[1]
        while unseen>0:
            unseen-=x[1]-1
            pages+=1
        return pages
    if name=="cascade":
        return sum(x[1]**n for n in range(a))
    if name=="duty":
        return sum(day%(x[1]+x[2])<x[1] for day in range(a))
    if name=="cursor":
        return (a+x[2])%x[1]
    if name=="playoff":
        rounds=0
        while a>1:
            a-=a//2
            rounds+=1
        return rounds
    if name=="reservoir":
        for _ in range(x[3]):
            a=max(0,a-x[1])+x[2]
        return a
    assert name=="stair"
    paths=[1]
    for n in range(1,a+1):
        paths.append(paths[-1]+(paths[n-x[1]] if n>=x[1] else 0))
    return paths[-1]


class Replay:
    def __init__(self,forms):
        self.forms=iter(forms)
    def generate(self,prompt):
        return dict(expression=next(self.forms))


def emit(case,**fields):
    print("R001 "+json.dumps(dict(case=case,**fields),sort_keys=True),flush=True)


def main():
    assert __debug__
    with TemporaryDirectory() as tmp:
        zero,lab=archive(Path(tmp))
        from axi.task import digest,parse
        if sys.argv[1]=="--replay":
            records=[parse(line) for line in Path(sys.argv[2]).read_bytes().splitlines()]
            data={r["name"]:{k:v for k,v in r.items() if k!="case"} for r in records if r["case"]=="choice"}
            fingerprint=next(r["sha"] for r in records if r["case"]=="frozen")
            assert next(r["zip"] for r in records if r["case"]=="env")==ZIP
            recorded={r["name"]:r for r in records if r["case"]=="grade"}
        else:
            data=parse((Path(os.environ["RUNNER_TEMP"])/"axi-r042.json").read_bytes())
            fingerprint=sys.argv[1]
            recorded=None
        assert digest(data)==fingerprint and set(data)==set(ALL)
        assert set(KITS)==set(SLOTS)|set(ALTERNATIVES)
        for name in ALL:
            record=data[name]
            check=solve(zero,lab,name,Replay(record.get("forms",[])))
            assert check=={k:v for k,v in record.items() if k not in ("direct","proposals")}
            start,*tests=rows(name)
            assert len(set(tests))==64 and start not in tests
            assert [z["i"] for z in record["direct"]]==list(DIRECT)
            actual=[expected(name,x) for x in tests]
            assert len(set(actual))>1
            def codes(values,references):
                return "".join("H" if guess is None else "C" if guess==value else "W"
                               for guess,value in zip(values,references,strict=True))
            scores={k:codes(v,actual) for k,v in record["values"].items()}
            scores["direct"]=codes([e["v"] for e in record["direct"]],[actual[i] for i in DIRECT])
            scores["paired"]="".join(scores["text"][i] for i in DIRECT)
            confirmed=None
            shared=record.get("shared")
            if shared:
                plan=zero.parse_question(record["q"])[0]
                x=tuple(shared["stock"][label] for label in plan.names)
                correct=expected(name,x)
                assert len(shared["candidates"])>=2 and x not in tests
                confirmed=(shared["predicted"]!=correct and shared["actual"]==correct and
                    all(lab.compile_trial(record["forms"][i-1],len(x))(x)==shared["predicted"]
                        for i in shared["candidates"]))
            result=dict(name=name,group="kits" if name in KITS else "outside",codes=scores,
                        confirmed=confirmed,truth=actual)
            if recorded is not None:
                assert dict(case="grade",**result)==recorded[name]
            emit("grade",**result)
        emit("complete",sha=fingerprint,contracts=len(ALL),inputs=len(ALL)*64,paired=len(ALL)*len(DIRECT))


if __name__=="__main__":
    main()

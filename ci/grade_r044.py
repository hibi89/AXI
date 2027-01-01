"""Independent grade after the model and choices are frozen.

The fault-injection panel runs later and separately. One unaffected formula
serves as a positive control. None of the three enters the live-model panel.
"""
from pathlib import Path
import json
import os
import re
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from speed_r044 import TEMPLATES,rows,archive,solve,DIST,ZIP
from grade_r042 import emit,Replay,DIRECT


def expected(name,x):
    a=x[0]
    def screens(n,size,repeat):
        seen=pages=0
        while seen<n:
            seen+=size-(repeat if pages else 0)
            pages+=1
        return pages
    def worked(n,cycle):
        return sum(cycle)*(n//len(cycle))+sum(cycle[:n%len(cycle)])
    def refill(n,take,add,days):
        for day in range(days):
            n=max(0,n-take)+add
        return n
    def wait(n,period):
        return next(t-n for t in range(n,n+period) if t%period==0)
    def groups(n,size):
        return len(range(0,n,size))
    def move(n,count,start):
        return (start+n)%count
    if name=="catalog":
        return groups(screens(a,12,3),5)
    if name=="roster":
        return groups(worked(a,[1,1,1,1,1,0,0]),4)
    if name=="pantry":
        return groups(refill(a,6,2,4),7)
    if name=="platform":
        return move(wait(a,17),11,3)
    if name=="calendar":
        return worked(move(a,19,5),[1,1,0,0,0])
    if name=="carton":
        return groups(move(groups(a,8),9,4),2)
    if name=="booklet":
        return groups(screens(worked(a,[1,1,1,1,0,0,0]),7,1),3)
    assert name=="transfer"
    return wait(refill(screens(a,5,2),1,4,5),13)


def controls(zero,lab,name,tests):
    duty="(4*(a//7)+min(4,a%7))"
    ideal={
        "catalog":"(min(1,a)+max(0,(a-4)//9)+4)//5",
        "roster":"(a//7*5+min(a%7,5)+3)//4",
        "pantry":"(max(2,a-16)+6)//7",
        "platform":"((-a)%17+3)%11",
        "calendar":"((a+5)%19)//5*2+min(((a+5)%19)%5,2)",
        "carton":"(((a+7)//8+4)%9+1)//2",
        "booklet":f"(min(1,{duty})+max(0,({duty}-2)//6)+2)//3",
        "transfer":"(-max(16,min(1,a)+max(0,(a-3)//3)+15))%13",
    }[name]
    q=TEMPLATES[name].format(37)
    sources=[re.sub(r"\ba\b",v,ideal) for v in ("(a%128)","(a-128*(a//128))")]+[ideal]
    faulty,other,good=[lab.compile_trial(f,1) for f in sources]
    for n in range(128):
        assert faulty((n,))==other((n,))==good((n,))==expected(name,(n,))
    sample=zero.answer(q,formulas=sources)
    assert zero.verify_answer(q,sample)
    joint=sample["lab"]["shared"]
    assert sample["lab"]["predictions"][2]["errors"]==0
    assert not zero.answer(q,formulas=[ideal]*3)["lab"]["shared"]
    if joint:
        x=tuple(joint["stock"].values())
        assert x[0]>=128 and x not in tests
        assert faulty(x)==other(x)==joint["predicted"]!=expected(name,x)==joint["actual"]==good(x)
        assert joint["candidates"]==[1,2]
    bad=[]
    for x in tests:
        assert good(x)==expected(name,x)
        assert faulty(x)==other(x)
        bad.append("C" if faulty(x)==good(x) else "W")
    return dict(ideal=ideal,witness=joint,before="".join(bad),clean_alarm=False)


def main():
    assert __debug__
    with TemporaryDirectory() as tmp:
        zero,lab=archive(Path(tmp),DIST,ZIP)
        from axi.task import digest,parse
        if sys.argv[1]=="--replay":
            records=[parse(line) for line in Path(sys.argv[2]).read_bytes().splitlines()]
            data={r["name"]:{k:v for k,v in r.items() if k!="case"} for r in records if r["case"]=="choice"}
            fingerprint=next(r["sha"] for r in records if r["case"]=="frozen")
            assert next(r["zip"] for r in records if r["case"]=="env")==ZIP
            recorded={r["name"]:r for r in records if r["case"]=="grade"}
        else:
            data=parse((Path(os.environ["RUNNER_TEMP"])/"axi-r044.json").read_bytes())
            fingerprint=sys.argv[1]
            recorded=None
        assert digest(data)==fingerprint and set(data)==set(TEMPLATES)
        for name in TEMPLATES:
            record=data[name]
            check=solve(zero,lab,name,Replay(record.get("forms",[])),TEMPLATES,rows)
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
                x=tuple(shared["stock"].values())
                correct=expected(name,x)
                assert len(shared["candidates"])>=2 and x not in tests
                confirmed=(shared["predicted"]!=correct and shared["actual"]==correct and
                    all(lab.compile_trial(record["forms"][i-1],1)(x)==shared["predicted"]
                        for i in shared["candidates"]))
            panel=controls(zero,lab,name,tests)
            result=dict(name=name,group="flow",codes=scores,confirmed=confirmed,truth=actual,panel=panel)
            if recorded is not None:
                assert dict(case="grade",**result)==recorded[name]
            emit("grade",**result)
        emit("complete",sha=fingerprint,contracts=len(TEMPLATES),inputs=len(TEMPLATES)*64,paired=len(TEMPLATES)*len(DIRECT))


if __name__=="__main__":
    main()

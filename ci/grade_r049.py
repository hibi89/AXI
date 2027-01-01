"""Grade the fixed AX ZERO 1.2 archive only after its model and decisions stop."""
from pathlib import Path
import json
import os
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from speed_r049 import TEMPLATES,rows,archive,solve,DIST,ZIP
from grade_r042 import emit,Replay,DIRECT


from grade_r045 import check as reference

PLANS={
    "workshift":[("근무",6,3),("대기",23)],
    "selection":[("화면",18,4),("근무",3,1),("포장",8)],
    "market":[("보충",9,4,9),("화면",10,2),("포장",6)],
    "rounds":[("포장",11),("대진",3)],
    "switch":[("포장",27),("대기",41),("포장",50)],
    "quota":[("회전",29,17),("보충",8,2,3),("근무",2,2)],
    "rotation":[("근무",3,4),("포장",9),("대기",31)],
    "archive":[("화면",13,3),("대진",5),("회전",12,1),("보충",2,5,4)],
}


def expected(name,x):
    return reference(PLANS[name],x[0])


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
            data=parse((Path(os.environ["RUNNER_TEMP"])/"axi-r049.json").read_bytes())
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
            from axi.zero_process import line_points,reverse_points
            extra=reverse_points(zero.parse_question(record["q"])[0].steps)
            assert not set(n for n, in tests)&set(line_points()+extra)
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
            result=dict(name=name,group="flow",codes=scores,confirmed=confirmed,truth=actual,distinct=len(set(actual)),extra=extra)
            if recorded is not None:
                assert dict(case="grade",**result)==recorded[name]
            emit("grade",**result)
        emit("complete",sha=fingerprint,contracts=len(TEMPLATES),inputs=len(TEMPLATES)*64,paired=len(TEMPLATES)*len(DIRECT))


if __name__=="__main__":
    main()

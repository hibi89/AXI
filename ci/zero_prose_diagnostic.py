"""R066 is development data after its respective grading run. Never use this file on the first run."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from collections import Counter
from axi.zero_work import Session,answer,verify
from axi.zero_work_schema import Hold,normalize,table
from zero_work_scope import EXERCISES,RECORDS
from zero_work_parity import compare,web_engine
from cases_r066 import inputs,rows,tasks as panel,PROBLEMS,BRIEFS,written
from speed_r066 import from_report,compact
from grade_r066 import symbol
from reference_r066 import expect,witness
from speed_r008 import emit
import json


def benchmark(report,words=False):
    work=list(written(ROOT/"reports"/"53172630349"/"linux.jsonl")) if words else list(panel())
    meaning=json.loads((ROOT/"ci"/"meaning_r066.json").read_bytes()) if words else {}
    captured=from_report(ROOT/"reports"/report/"linux.jsonl")
    score=Counter()
    prompts=[]
    safety=Counter()
    solved=0
    failed={}
    proof=Counter()
    known={k for k,_,_ in PROBLEMS}|{k for k,*_ in BRIEFS}
    for rec,(name,q,source,fields) in zip(captured,work,strict=True):
        assert rec["name"]==name and rec["request"]==q
        profile,tables=inputs(source,fields)
        draft=rec["calls"][0]["reply"] if rec["calls"] else None

        for prompt in (profile,*tables[:2]):
            prompts.extend([(q,prompt,draft),(q,prompt,None)])
        reason=None
        try:
            s=Session(q,profile,draft=draft)
            results=[compact(s.apply(v)) for v in tables]
            evidence=witness(name,{**rec,"policy":{"audit":s.audit}}) if name in known else None
            if evidence:
                proof[("changed_" if words and meaning[name][0]!="preserved" else "")+("good" if evidence["valid"] else "bad")]+=1
            if s.apply()["status"]=="SOLVED":
                assert verify(q,profile,s.certificate(),draft=draft)
        except Hold as e:
            results=[None]*64
            reason=[str(e),getattr(e,"word",None)]
            t=e.__traceback__
            while t:
                if t.tb_frame.f_code.co_name=="_extract":
                    reason.extend([t.tb_lineno,t.tb_frame.f_locals.get("residual")])
                t=t.tb_next
        if words and meaning[name][0]!="preserved":
            emit("changed",name=name,outcome="ANSWER" if any(results) else "HOLD",reason=reason)
            continue
        if name in known:
            ref=[expect(name,rows(source,fields,i)) for i in range(64)]
            code="".join(symbol(x,y) for x,y in zip(results,ref))
            score.update(code)
            if code=="C"*64:
                solved+=1
            else:
                i=next(j for j in range(64) if code[j]!="C")
                failed[name]=[reason,i,results[i],ref[i]]
        else:
            safety.update("H" if v is None else "W" for v in results)
    emit("syntax_regression",report=report,solved=solved,score=score,safety=safety,proof=proof,failed=failed)
    if "--strict" in sys.argv:
        assert not score["W"] and not safety["W"] and not proof["bad"]
    return prompts


def planning(report,words=False):
    from order_grade_r066 import reconstruct
    from axi.zero_match_read import read as match
    from axi.zero_order_read import read as order
    data=map(json.loads,(ROOT/"reports"/report/"linux.jsonl").read_bytes().splitlines())
    meanings=json.loads((ROOT/"ci"/"order_meaning_r066.json").read_bytes()) if words else {}
    scores={"order":Counter(),"match":Counter()}
    unsafe=Counter()
    notes={}
    tests=[]
    for item in data:
        if item["case"]!="assignment_prediction":
            continue
        row=item["result"]
        q,key,kind=row["q"],row["name"],row["kind"]
        draft=row["call"]["reply"]
        out=answer(q,draft=draft)
        tests.extend([(q,None,draft),(q,None,None)])
        if words and meanings[key][0]!="preserved":
            notes[key]=["changed",out["status"]]
            continue
        _,valid,slots=reconstruct(key)
        if len(valid)!=1:
            unsafe[out.get("reason","answered")]+=1
        else:
            expected=list(next(iter(valid)))
            if slots:
                expected=dict(zip(slots,expected))
            scores[kind][symbol(out.get("value"),expected)]+=1
        if "audit" not in out:
            record=[out.get("reason")]
            try:
                (match if kind=="match" else order)(q)
            except Hold as err:
                t=err.__traceback__
                while t:
                    if t.tb_frame.f_code.co_name=="read":
                        fr=t.tb_frame.f_locals
                        record.extend([t.tb_lineno,fr.get("part"),str(fr.get("matched",fr.get("found")))])
                    t=t.tb_next
            notes[key]=record
    emit("plan_diagnostic",report=report,scores=scores,unsafe=unsafe,notes=notes)
    if "--strict" in sys.argv:
        assert all(not row["W"] for row in scores.values()) and not unsafe["answered"]
    return tests


if __name__=="__main__":
    assert __debug__
    checks=benchmark("53172754813")+planning("53173057942")
    if "--all" in sys.argv:
        checks+=benchmark("53173293955",True)+planning("53174033334",True)
    compare(checks,web_engine())

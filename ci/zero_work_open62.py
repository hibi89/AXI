"""R062 is development data after its respective grading run. Never use this file on the first run."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from collections import Counter
from axi.zero_work import Session,answer,verify
from axi.zero_work_schema import Hold,normalize,table
from zero_work_scope import EXERCISES,RECORDS
from zero_work_parity import compare,web_engine
from cases_r062 import inputs,rows,tasks as panel,PROBLEMS,BRIEFS,written
from speed_r062 import from_report,compact
from grade_r062 import symbol
from reference_r062 import expect,witness
from speed_r008 import emit
import json


def benchmark(report,words=False):
    work=list(written(ROOT/"reports"/"53168229615"/"linux.jsonl")) if words else list(panel())
    meaning=json.loads((ROOT/"ci"/"meaning_r062.json").read_bytes()) if words else {}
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
                altered=words and meaning[name][0]!="preserved"
                if not evidence["valid"]:
                    emit("misread",name=name,witness=evidence,probe=s.audit["counterexample"],guide=s.guide,
                         scope="changed_meaning" if altered else "original_goal")
                prefix="changed_" if altered else ""
                proof[prefix+("good" if evidence["valid"] else "bad")]+=1
            if s.apply()["status"]=="SOLVED":
                assert verify(q,profile,s.certificate(),draft=draft)
        except Hold as e:
            results=[None]*64
            reason=[str(e),getattr(e,"word",None)]
            t=e.__traceback__
            while t:
                if t.tb_frame.f_code.co_name not in ("benchmark","need","__init__"):
                    reason.append([t.tb_frame.f_code.co_name,t.tb_lineno,t.tb_frame.f_locals.get("residual"),t.tb_frame.f_locals.get("word")])
                t=t.tb_next
        if "--trace" in sys.argv:
            emit("diagnostic",name=name,question=q,outcome="answer" if any(results) else "hold",info=reason)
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


if __name__=="__main__":
    assert __debug__
    rows_for_comparison=benchmark("53168593768",True)
    if "--all" in sys.argv:
        rows_for_comparison+=benchmark("53168552662")
    rows_for_comparison.extend((q,RECORDS,None) for q,ref in EXERCISES)
    sys.path.insert(0,str(ROOT/"tests"))
    from test_zero_work_batches import DATA,BASE,OPS,INVALID
    rows_for_comparison.extend((q,DATA,BASE) for q,*rest in OPS)
    rows_for_comparison.extend((q,DATA,BASE) for q in INVALID)
    if "--native" not in sys.argv:
        compare(rows_for_comparison,web_engine())

"""R055 is development data after R055E/F. Never use this file on the first run."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from collections import Counter
from axi.zero_work import Session,answer,verify
from axi.zero_work_schema import Hold,normalize,table
from zero_work_scope import EXERCISES,RECORDS
from zero_work_parity import compare,web_engine
from cases_r055 import inputs,rows,panel,PROBLEMS
from speed_r055 import from_report,variations,compact
from grade_r055 import symbol
from reference_r055 import expect,witness
from speed_r008 import emit
import json


def benchmark(report,words=False):
    work=variations(ROOT/"reports"/"53161497402"/"linux.jsonl") if words else list(panel())
    meaning=json.loads((ROOT/"ci"/"meaning_r055.json").read_bytes()) if words else {}
    captured=from_report(ROOT/"reports"/report/"linux.jsonl")
    score=Counter()
    prompts=[]
    safety=Counter()
    solved=0
    failed={}
    proof=Counter()
    known={k for k,_,_ in PROBLEMS}
    for rec,(name,q,source,fields) in zip(captured,work,strict=True):
        assert rec["name"]==name and rec["request"]==q
        profile,tables=inputs(source,fields)
        draft=rec["calls"][0]["reply"]
        if words and meaning[name][0]!="preserved":
            continue
        for prompt in (profile,*tables[:2]):
            prompts.extend([(q,prompt,draft),(q,prompt,None)])
        reason=None
        try:
            s=Session(q,profile,draft=draft)
            results=[compact(s.apply(v)) for v in tables]
            evidence=witness(name,{**rec,"policy":{"audit":s.audit}}) if name in known else None
            if evidence:
                proof["good" if evidence["valid"] else "bad"]+=1
            if s.apply()["status"]=="SOLVED":
                assert verify(q,profile,s.certificate(),draft=draft)
        except Hold as e:
            results=[None]*64
            reason=str(e)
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
    rows_for_comparison=benchmark("53161678638")+benchmark("53161901706",True)
    rows_for_comparison.extend((q,RECORDS,None) for q,ref in EXERCISES)
    sys.path.insert(0,str(ROOT/"tests"))
    from test_zero_work_batches import DATA,BASE,OPS,INVALID
    rows_for_comparison.extend((q,DATA,BASE) for q,*rest in OPS)
    rows_for_comparison.extend((q,DATA,BASE) for q in INVALID)
    if "--native" not in sys.argv:
        compare(rows_for_comparison,web_engine())

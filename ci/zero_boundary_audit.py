"""After-observation fault regression. No score here counts as a new problem."""
from pathlib import Path
import json
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero import answer,parse_question,verify_answer
from axi.zero_process import line_points,reverse_points
from speed_r045 import scenarios
from grade_r045 import check


def main():
    assert __debug__
    path=ROOT/"reports"/"53141477904"/"chains.jsonl"
    records=[r for r in map(json.loads,path.read_bytes().splitlines()) if r["case"]=="transfer"]
    misses=before=after=detected=0
    probes=[]
    for record,(ops,q,inputs) in zip(records,scenarios(),strict=True):
        assert q==record["question"]
        plan=parse_question(q)[0]
        points=reverse_points(plan.steps)
        probes.append(len(points))
        assert not set(points)&set(line_points())
        h=record["hypothesis"]
        candidates=[]
        if "W" in record["before"]:
            assert h["period"]==1 and h["delta"]==0 and h["start"] in (0,1)
            k=h["initial"][-1]
            candidates=[str(k),f"{k} + a - a"] if not h["start"] else [
                f"{k} * min(1,a)",f"{k} * (a - max(0,a-1))"]
            assert all(check(ops,n)==(k if n or not h["start"] else 0) for n in line_points())
        result=answer(q,formulas=candidates,vary=[(n,) for n in inputs])
        assert verify_answer(q,result)
        lab=result["lab"]
        assert lab["boundary_probes"]==len(points)
        if candidates:
            w=lab["shared"]
            assert w and w["candidates"]==[1,2]
            n=w["stock"]["시작 수량"]
            assert n in points and w["actual"]==check(ops,n)!=w["predicted"]
            assert lab["sequence"]["status"]=="rejected"
            detected+=1
            print("R001 "+json.dumps(dict(case="boundary",os=sys.platform,index=record["index"],
                question=q,forms=candidates,additional=len(points),input=n,actual=w["actual"],
                guess=w["predicted"],previous_errors=record["before"].count("W"))))
        elif lab["shared"]:
            raise AssertionError("candidate-free alarm")
        before+=record["before"].count("W")
        for x,r in zip(inputs,result["variations"],strict=True):
            truth=check(ops,x)
            misses+=int(r["value"]!=truth)
            if lab["sequence"]["status"]=="checked":
                after+=int(r["method"]=="rejected")
    print("R001 "+json.dumps(dict(case="boundary_audit",os=sys.platform,before=before,after=after,
        refuted=detected,output_errors=misses,checks=len(records)*32,
        probes=[min(probes),sum(probes),max(probes)])))
    assert before==10 and after==0 and detected==5 and misses==0


if __name__=="__main__":
    main()

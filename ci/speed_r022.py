"""Freeze decisions before the separate grading process. No imports from the grader."""
import sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from tempfile import TemporaryDirectory
from speed_r008 import request,runtime,emit,ms,monotonic
from speed_domains20 import TASKS,inputs
from axi.task import canonical,digest,parse
from axi.zero_selfcheck import decide,normalize
from axi.backend40 import ERRORS

from axi.zero_recheck import recheck
from axi.zero_selfcheck import screen
from axi.zero_discover import discover


from axi.zero_edit import repair
from axi.zero_lower import as_predicate, repair as revised

def controls():
    p=[dict(x=i) for i in (0,1,7)]
    def no_call(_):
        raise AssertionError("extra challenge")
    r,_=decide(" x+1","x+1",no_call,p,"count")
    assert r["selfcheck"]=="x + 1"
    r,m=decide("x","x+1",lambda x:"x+2",p,"count")
    assert not r["selfcheck"] and m["witness"]==0
    r,_=decide("x-1","x",lambda x:"x+0",p,"count")
    assert r["selfcheck"]=="x"
    r,_=decide("x+7","x+7",no_call,p,"count")
    assert r["selfcheck"]  # Even identical wrong answers can agree.
    for bad in ("x.method()", "__import__('sys')", "x.__class__"):
        try:
            normalize(bad)
        except ERRORS:
            continue
        raise AssertionError("unsafe normalization")
    q=[dict(x=i) for i in range(12)]
    def test(r):
        return discover(["x","x+1"],r,q,"count",["x"])
    assert test("result == x")[0]=="x"
    for r in ["True","result","__import__('os')","result==result","1//0"]:
        assert test(r)[0] is None
    assert test("result == x+1")[0]=="x + 1"  # false hypotheses remain possible
    assert repair(["x+1","x+1"],"result == x",q,"count",["x"])[0]
    assert repair(["x+1","x+1"],"result == x * 5",q,"count",["x"])[0] is None
    assert as_predicate("x")=="result == x"
    assert as_predicate("result == x if x else 0")=="result == x if x else result == 0"
    assert revised(["x+1 if x else 0"]*2,as_predicate("x"),q,"count",["x"])[0]
    emit("controls",split_hold=True,negative=True,shared_error_possible=True,unsafe_rejected=3)


def main():
    assert __debug__
    controls()
    emit("env",os=sys.platform,cpu=os.cpu_count(),python=sys.version.split()[0],gpu="NOT_RUN")
    plans={}
    data=parse((ROOT/'reports/53125747679/proposals.json').read_bytes())[sys.platform]
    assert set(data)==set(TASKS)
    for name,(_,shape,fields) in TASKS.items():
        probes=inputs(name,"probe-020",48,True)
        rule,sources=data[name]
        base,info=recheck(sources,probes,shape,fields)
        auto,audit=discover(sources,rule,probes,shape,fields)
        routes=dict(first=sources[0],retry=next((s for raw in sources if (s:=screen(raw,probes,shape)[0])),None),
                    base=base,auto=auto,strict=auto if audit["state"]=="selected" else None)
        routes['edit'],audit['edit']=repair(sources,rule,probes,shape,fields)
        lowered=as_predicate(rule)
        routes["revised"],audit["revision"]=revised(sources,lowered,probes,shape,fields)
        audit["lowered"]=lowered
        plans[name]=dict(routes=routes,sources=sources,rule=rule,info=info,audit=audit,probes=digest(probes))
        emit("choice",name=name,**plans[name])
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r022.json"
    with path.open("xb") as f:
        f.write(canonical(plans).encode())
    emit("frozen",sha=digest(plans),tasks=len(plans))
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
        f.write("fingerprint="+digest(plans)+"\n")

if __name__=="__main__":
    main()

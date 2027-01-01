"""Freeze decisions before the separate grading process. No imports from the grader."""
import sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from speed_r008 import emit,ms,monotonic
from speed_domains17 import TASKS,inputs
from axi.task import canonical,digest,parse
from axi.zero_selfcheck import decide,normalize
from axi.backend40 import ERRORS

from axi.zero_recheck import recheck


from axi.zero_properties import validate
from speed_rules19 import RULES

def main():
    assert __debug__
    p=[dict(x=i) for i in (0,1,7)]
    def check(a,b,shape="count"):
        return recheck([a,b],p,shape,["x"])[0]
    assert check("x","x+1") is None
    assert check("0","0") is None
    assert check("x+7","x+7")  # shared errors are still possible
    assert check("sum([i for i in range(x)], [])","0","ints")
    assert check("sum([__import__('sys') for i in range(x)])","0","ints") is None
    assert validate("x+1",p,"count",[("bounded","x")])[0] is None
    assert validate("x",p,"count",[("bounded","x")])[0]=="x"
    assert validate("x",p,"count",[("unknown","x")])[0] is None
    emit("controls",split_hold=True,constant_hold=True,unsafe_hold=True,shared_error_possible=True)
    emit("env",os=sys.platform,cpu=os.cpu_count(),python=sys.version.split()[0],gpu="NOT_RUN")
    raw=parse((ROOT/"reports/53124190887/proposals.json").read_bytes())[sys.platform]
    assert set(raw)==set(TASKS)
    plans={}
    for name,(_,shape,domain) in TASKS.items():
        probes=inputs(name,"probe-017",48,True)
        sources=raw[name]
        t=monotonic()
        routes,info=decide(*sources[:2],lambda x:sources[2],probes,shape)
        assert len(sources)==len(info["diagnostics"])
        routes["recheck"],audit=recheck(sources,probes,shape,domain)
        routes['checked'],audit['property_result']=validate(routes['recheck'],probes,shape,RULES.get(name,[]))
        plans[name]=dict(routes=routes,sources=sources,info=info,audit=audit,probes=digest(probes))
        emit("choice",name=name,elapsed=ms(t),**plans[name])
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r019.json"
    with path.open("xb") as f:
        f.write(canonical(plans).encode())
    emit("frozen",sha=digest(plans),tasks=len(plans))
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
        f.write("fingerprint="+digest(plans)+"\n")

if __name__=="__main__":
    main()

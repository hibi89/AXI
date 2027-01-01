"""After freeze only. No feedback channel to the model or the selector."""
import os,sys,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero_recheck import variations
from axi.zero_discover import evaluate_rule,normalize
from speed_domains25 import TASKS,inputs
from speed_r008 import emit
from axi.task import parse,digest,canonical
from axi.expression import Program
from axi.backend40 import ERRORS


def expected(name,x):
    if name=="thermostat":
        return len([r for r in x["requests"] if not x["low"]<=r<=x["high"]])
    if name=="podium":
        values=set(x["heights"])
        if values:
            values.remove(max(values))
        return max(values,default=0)
    if name=="beacon":
        import math
        return x["end"]//math.lcm(x["a"],x["b"])
    if name=="relay":
        s=x["times"]
        best=min(s,default=0)
        return [v-best for v in s]
    if name=="paper":
        return x["a"]*x["b"]-1
    if name=="tunnel":
        return len(range(0,x["train"]+x["tunnel"],x["speed"]))
    if name=="pixels":
        p=[0]+x["pixels"]+[0]
        return [i for i in range(len(p)-2) if p[i:i+3]==[0,1,0]]
    assert name=="museum"
    s=x["visitors"]
    return max((a+b for a,b in zip(s,s[1:])),default=0)


def mark(source,items,answers):
    if not source:
        return "H"*len(items)
    try:
        program=Program(source)
    except ERRORS:
        return "H"*len(items)
    codes=[]
    for x,truth in zip(items,answers):
        try:
            output=program.run(x)
            codes.append("C" if canonical(output)==canonical(truth) else "W")
        except ERRORS:
            codes.append("H")
    return "".join(codes)


def main():
    assert __debug__
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r026.json"
    plans=parse(path.read_bytes())
    assert set(plans)==set(TASKS) and digest(plans)==sys.argv[1]
    for name in TASKS:
        frozen=plans[name]
        probes=inputs(name,"probe-025",48,True)
        assert digest(probes)==frozen["probes"]
        used=set(map(digest,probes))
        for batch in variations(probes,TASKS[name][2]).values():
            used.update(map(digest,batch))
        check=inputs(name,"confirm-025",48,False,used)
        assert digest(check)==frozen["audit"]["confirm"]
        used.update(map(digest,check))
        for batch in variations(check,TASKS[name][2]).values():
            used.update(map(digest,batch))
        used.update(map(digest,inputs(name,"score-025",64,False,used)))
        blind=frozen["audit"]["blind"]
        used.update(map(digest,blind["anchors"]+blind["edges"]))
        items=inputs(name,"score-026",64,False,used)
        assert len(set(map(digest,items))-used)==64
        assert len(set(map(digest,items+probes)))==112
        answers=[expected(name,x) for x in items]
        assert len(set(map(digest,answers)))>=2
        codes={arm:mark(source,items,answers) for arm,source in frozen["routes"].items()}
        try:
            pred=Program(normalize(frozen["rule"]))
            rejects=sum(not evaluate_rule(pred,x,y) for x,y in zip(items,answers))
        except ERRORS:
            rejects=None
        try:
            pred=Program(normalize(frozen["audit"]["lowered"]))
            post=sum(not evaluate_rule(pred,x,y) for x,y in zip(items,answers))
        except ERRORS:
            post=None
        try:
            pred=Program(normalize(frozen["audit"]["review"]["rule"]))
            final=sum(not evaluate_rule(pred,x,y) for x,y in zip(items,answers))
        except ERRORS:
            final=None
        witnesses=frozen["audit"]["counter"]["witnesses"]
        true_errors=sum(w["y"]!=expected(name,w["x"]) for w in witnesses)
        emit("grade",name=name,true_errors=true_errors,final=final,post=post,rejects=rejects,inputs=digest(items),codes=codes)
    emit("complete",sha=digest(plans),tests=len(plans)*64*8)

if __name__=="__main__":
    main()

"""After freeze only. No feedback channel to the model or the selector."""
import os,sys,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero_recheck import variations
from axi.zero_discover import evaluate_rule,normalize
from zero_domains30 import TASKS,inputs
from speed_r008 import emit
from axi.task import parse,digest,canonical
from axi.expression import Program
from axi.backend40 import ERRORS


from functools import lru_cache
# Independent, explicit consumption vectors per unit. Never imported by the selector.
COSTS={
 "axles": [(2,4,3)],
 "crates": [(4,1),(3,2),(2,3)],
 "glue": [(i,2-i+j,3-j) for i in range(3) for j in range(4)],
 "lights": [(2,5),(5,1)],
 "bouquet": [(3,1,2),(2,2,2)],
 "lunch": [(1,2,0),(2,0,3)],
 "paper": [(2+i,2+j,5-i-j) for i in range(4) for j in range(4-i)],
 "tools": [(1+i,2-i+j,1-j+k,2-k) for i in range(3) for j in range(2) for k in range(3)],
}

@lru_cache(None)
def best(name,state):
    value=0
    for cost in COSTS[name]:
        remaining=tuple(a-b for a,b in zip(state,cost,strict=True))
        if min(remaining)>=0:
            value=max(value,1+best(name,remaining))
    return value

def expected(name,x):
    return best(name,tuple(x[k] for k in TASKS[name][2]))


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
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r030.json"
    plans=parse(path.read_bytes())
    assert set(plans)==set(TASKS) and digest(plans)==sys.argv[1]
    for name in TASKS:
        frozen=plans[name]
        probes=inputs(name,"probe-030",48,True)
        assert digest(probes)==frozen["probes"]
        used=set(map(digest,probes))
        for batch in variations(probes,TASKS[name][2]).values():
            used.update(map(digest,batch))
        check=inputs(name,"confirm-030",48,False,used)
        assert digest(check)==frozen["audit"]["confirm"]
        used.update(map(digest,check))
        for batch in variations(check,TASKS[name][2]).values():
            used.update(map(digest,batch))
        blind=frozen["audit"]["blind"]
        used.update(map(digest,blind["anchors"]+blind["edges"]))
        items=inputs(name,"score-030",64,False,used)
        assert len(set(map(digest,items))-used)==64
        assert len(set(map(digest,items+probes)))==112
        answers=[expected(name,x) for x in items]
        assert len(set(map(digest,answers)))>=2
        codes={arm:mark(source,items,answers) for arm,source in frozen["routes"].items()}
        data=frozen["text"]
        assert digest(items)==data["inputs"]
        codes["text"]="".join("H" if y is None else "C" if y==v else "W"
                              for y,v in zip(data["values"],answers,strict=True))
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
    emit("complete",sha=digest(plans),tests=len(plans)*64*9)

if __name__=="__main__":
    main()

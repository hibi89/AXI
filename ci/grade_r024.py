"""After freeze only. No feedback channel to the model or the selector."""
import os,sys,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero_recheck import variations
from axi.zero_discover import evaluate_rule,normalize
from speed_domains23 import TASKS,inputs
from speed_r008 import emit
from axi.task import parse,digest,canonical
from axi.expression import Program
from axi.backend40 import ERRORS


def expected(name,x):
    if name=="elevator":
        return max(itertools.accumulate(x["trips"],initial=0))
    if name=="clamp":
        k=x["limit"]
        return [sorted((-k,v,k))[1] for v in x["wave"]]
    if name=="shutter":
        return len(range(x["start"],x["stop"]+1,x["period"]))
    if name=="barter":
        n=x["empties"]
        drinks=0
        while n>=x["rate"]:
            drinks+=1
            n-=x["rate"]-1
        return drinks
    if name=="badge":
        from collections import Counter
        return sum(n==2 for n in Counter(x["ids"]).values())
    if name=="stairs":
        return sum(len(range(0,x[k],x["stride"])) for k in ("rise","fall"))
    if name=="stream":
        it=iter(x["stream"])
        return list(map(sum,zip(*[it]*x["width"])))
    assert name=="balance"
    a,b=sorted([x["left"],x["right"]])
    return (a+b)//2-a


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
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r024.json"
    plans=parse(path.read_bytes())
    assert set(plans)==set(TASKS) and digest(plans)==sys.argv[1]
    for name in TASKS:
        frozen=plans[name]
        probes=inputs(name,"probe-023",48,True)
        assert digest(probes)==frozen["probes"]
        used=set(map(digest,probes))
        for batch in variations(probes,TASKS[name][2]).values():
            used.update(map(digest,batch))
        check=inputs(name,"confirm-024",48,False,used)
        assert digest(check)==frozen["audit"]["confirm"]
        used.update(map(digest,inputs(name,"score-023",64,False,used)))
        used.update(map(digest,check))
        for batch in variations(check,TASKS[name][2]).values():
            used.update(map(digest,batch))
        items=inputs(name,"score-024",64,False,used)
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
        emit("grade",name=name,final=final,post=post,rejects=rejects,inputs=digest(items),codes=codes)
    emit("complete",sha=digest(plans),tests=len(plans)*64*7)

if __name__=="__main__":
    main()

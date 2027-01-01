"""After freeze only. No feedback channel to the model or the selector."""
import os,sys,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero_recheck import variations
from axi.zero_discover import evaluate_rule,normalize
from speed_domains20 import TASKS,inputs
from speed_r008 import emit
from axi.task import parse,digest,canonical
from axi.expression import Program
from axi.backend40 import ERRORS


def expected(name,x):
    if name=="echo":
        s=x["samples"]
        return sum(abs(u-v) for u,v in zip(s,s[1:]))
    if name=="lens":
        return list(itertools.accumulate(x["powers"]))
    if name=="ink":
        return divmod(x["ink"],x["cost"])[1]
    if name=="drones":
        return max(abs(x["a"]-x["c"]),abs(x["b"]-x["d"]))
    if name=="mosaic":
        w,h=x["w"],x["h"]
        return sum(i in (0,w-1) or j in (0,h-1) for i in range(w) for j in range(h))
    if name=="music":
        return sum(a>b for a,b in itertools.combinations(x["pitches"],2))
    if name=="festival":
        s=x["scores"]
        order=sorted(s,reverse=True)
        return [order.index(v)+1 for v in s]
    assert name=="mirror"
    s=x["signs"]
    return sum(a!=b for a,b in zip(s,reversed(s)))//2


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
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r022.json"
    plans=parse(path.read_bytes())
    assert set(plans)==set(TASKS) and digest(plans)==sys.argv[1]
    for name in TASKS:
        frozen=plans[name]
        probes=inputs(name,"probe-020",48,True)
        assert digest(probes)==frozen["probes"]
        used=set(map(digest,probes))
        for batch in variations(probes,TASKS[name][2]).values():
            used.update(map(digest,batch))
        used.update(map(digest,inputs(name,"score-020",64,False,used)))
        used.update(map(digest,inputs(name,"score-021",64,False,used)))
        items=inputs(name,"score-022",64,False,used)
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
        emit("grade",name=name,post=post,rejects=rejects,inputs=digest(items),codes=codes)
    emit("complete",sha=digest(plans),tests=len(plans)*64*7)

if __name__=="__main__":
    main()

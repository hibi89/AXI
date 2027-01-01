"""After freeze only. No feedback channel to the model or the selector."""
import os,sys,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from speed_rules19 import RULES
from axi.zero_properties import mirrors
from axi.zero_recheck import variations
from speed_domains17 import TASKS,inputs
from speed_r008 import emit
from axi.task import parse,digest,canonical
from axi.expression import Program
from axi.backend40 import ERRORS


def expected(name,x):
    if name=="parcel":
        return max(0,len(range(0,x["items"],x["size"]))-2)
    if name=="billing":
        return len(range(x["grace"],x["minutes"],x["block"]))*x["block"]
    if name=="packing":
        a=x["quantity"]
        out=[]
        while a:
            size=min(x["capacity"],a)
            out.append(size)
            a-=size
        return out
    if name=="stock":
        return [len(range(v,x["target"],x["pack"]))*x["pack"] for v in x["levels"]]
    if name=="names":
        return sorted(set(w.strip() for w in x["names"])-{""})
    if name=="type":
        n=0
        while (n+1)*x["glyph"]+n*x["space"]<=x["span"]:
            n+=1
        return n
    if name=="streak":
        return max([len(list(g)) for _,g in itertools.groupby(x["data"])]+[0])
    if name=="wrap":
        return divmod(x["bearing"]+x["delta"],360)[1]
    if name=="loss":
        a=x["data"]
        return [i for i,(p,q) in enumerate(zip(a,a[1:]),1) if p-q>=x["threshold"]]
    if name=="seats":
        return (x["seat"]%x["width"]) or x["width"]
    if name=="silent":
        return sum(max(0,len(list(g))-1) for k,g in itertools.groupby(x["data"]) if k==0)
    if name=="dedup":
        last={k:i for i,k in enumerate(x["codes"])}
        return sorted(last,key=last.get)
    if name=="overlap":
        return len(set(range(x["a"],x["a"]+x["u"]))&set(range(x["b"],x["b"]+x["v"])))
    assert name=="median"
    d=sorted(x["data"])
    return d[(len(d)-1)//2] if d else 0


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
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r019.json"
    plans=parse(path.read_bytes())
    assert set(plans)==set(TASKS) and digest(plans)==sys.argv[1]
    for name in TASKS:
        frozen=plans[name]
        probes=inputs(name,"probe-017",48,True)
        assert digest(probes)==frozen["probes"]
        prior=inputs(name,"score-017",64,False,map(digest,probes))
        used=set(map(digest,prior+probes))
        for batch in variations(probes,TASKS[name][2]).values():
            used.update(map(digest,batch))
        used.update(map(digest,inputs(name,"score-018",64,False,used)))
        for x in probes:
            used.update(map(digest,mirrors(x,RULES.get(name,[]))))
        items=inputs(name,"score-019",64,False,used)
        assert len(set(map(digest,items))-used)==64
        answers=[expected(name,x) for x in items]
        assert len(set(map(digest,answers)))>=2
        codes={arm:mark(source,items,answers) for arm,source in frozen["routes"].items()}
        emit("grade",name=name,inputs=digest(items),codes=codes)
    emit("complete",sha=digest(plans),tests=len(plans)*64*6)

if __name__=="__main__":
    main()

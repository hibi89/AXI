"""After freeze only. No feedback channel to the model or the selector."""
import os,sys,itertools
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero_recheck import variations
from axi.zero_discover import evaluate_rule,normalize
from speed_recipes28 import RECIPES
from axi.zero_allocate import microcases
from speed_domains27 import TASKS,inputs
from speed_r008 import emit
from axi.task import parse,digest,canonical
from axi.expression import Program
from axi.backend40 import ERRORS


def expected(name,x):
    if name=="dispatch":
        return len(set(range(x["a"],x["end"]+1,x["a"])) | set(range(x["b"],x["end"]+1,x["b"])))
    if name=="necklace":
        return max(n for n in range(min(x["red"],x["blue"])+1) if 3*n<=x["red"]+x["blue"])
    if name=="battery":
        charge=x["charge"]
        n=0
        while charge>=x["drain"]:
            n+=1
            charge+=1-x["drain"]
        return n
    if name=="hills":
        v=x["heights"]
        return sum(a<b>c for a,b,c in zip(v,v[1:],v[2:]))
    if name=="sleeves":
        return (-x["records"])%x["size"]
    if name=="keys":
        return sum(a==b for a,b in itertools.combinations(x["keys"],2))
    if name=="fence":
        return len(range(0,x["distance"],x["gap"]))+1
    assert name=="warehouse"
    return sum(w<=x["capacity"] for w in itertools.accumulate(x["boxes"]))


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
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r028.json"
    plans=parse(path.read_bytes())
    assert set(plans)==set(TASKS) and digest(plans)==sys.argv[1]
    for name in TASKS:
        frozen=plans[name]
        probes=inputs(name,"probe-027",48,True)
        assert digest(probes)==frozen["probes"]
        used=set(map(digest,probes))
        for batch in variations(probes,TASKS[name][2]).values():
            used.update(map(digest,batch))
        check=inputs(name,"confirm-027",48,False,used)
        assert digest(check)==frozen["audit"]["confirm"]
        used.update(map(digest,check))
        for batch in variations(check,TASKS[name][2]).values():
            used.update(map(digest,batch))
        blind=frozen["audit"]["blind"]
        used.update(map(digest,blind["anchors"]+blind["edges"]))
        used.update(map(digest,inputs(name,"score-027",64,False,used)))
        if name in RECIPES:
            used.update(digest(x) for x,y in microcases(TASKS[name][2],RECIPES[name]))
        items=inputs(name,"score-028",64,False,used)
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
    emit("complete",sha=digest(plans),tests=len(plans)*64*9)

if __name__=="__main__":
    main()

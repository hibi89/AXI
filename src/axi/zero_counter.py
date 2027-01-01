"""Candidate-blind boundary generation and counterexample-guided repairs."""
import ast
import copy
import re
from .expression import Program
from .zero_selfcheck import screen
from .zero_edit import edits
from .zero_recheck import recheck
from .backend40 import ERRORS


def tiny(domain):
    """Generate legal microcases without seeing any solver, predicate or task ID."""
    batch=[]
    for i in range(48):
        x={}
        for j,(key,d) in enumerate(domain.items()):
            if isinstance(d[0],int):
                lo,hi=d
                x[key]=min(hi,lo+(i if i<3 else (i*(2*j+1)+j*j)%7))
            else:
                _,lo,hi=d
                x[key]=[min(hi,lo+(i+k*k)%5) for k in range(i%5)]
        if x not in batch:
            batch.append(x)
        if len(batch)==8:
            break
    return batch


def interval(description,domain):
    # Restricted language: at most one counted instant per integer tick.
    m=re.search(r"after zero through (?:second |tick |day )?(\w+) inclusive",description.lower())
    if not m or m[1] not in domain or not all(isinstance(d[0],int) and d[0]>=1 for d in domain.values()):
        return None,[]
    key=m[1]
    rows=[]
    for i in range(1,7):
        for j in (0,1,2):
            row={k:min(hi,lo+(i-1 if k==key else j)) for k,(lo,hi) in domain.items()}
            if row not in rows:
                rows.append(row)
    return key,rows


def start_edits(raw,key):
    tree=ast.parse(raw,mode="eval")
    for i,node in enumerate(ast.walk(tree)):
        if not (isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=="range"):
            continue
        if len(node.args)==1 or (len(node.args)==2 and ast.unparse(node.args[0])=="0"):
            stop=node.args[-1]
            if key and ast.unparse(stop)!=key+" + 1":
                continue
            new=copy.deepcopy(tree)
            list(ast.walk(new))[i].args=[ast.Constant(1),stop]
            yield ast.unparse(new)


def challenge(previous,base,mode,shape,domain,probes,confirm,anchors,predictions,key,edges):
    record=dict(action="no_agreement",witnesses=[],matched=0)
    if mode!="agreement" or not base or previous!=base or shape not in ("int","count"):
        return previous,record
    pairs=[]
    if len(predictions)==2 and all(len(p)==len(anchors) for p in predictions):
        pairs=[(x,a) for x,a,b in zip(anchors,*predictions)
               if type(a) is int and type(b) is int and a==b and (shape!="count" or a>=0)]
    record["matched"]=len(pairs)
    def check(source):
        p=Program(source)
        return ([dict(x=x,y=p.run(x),limit=x[key]) for x in edges if p.run(x)>x[key]],
                [dict(x=x,y=p.run(x),estimate=a) for x,a in pairs if p.run(x)!=a])
    try:
        hard,soft=check(base)
    except ERRORS:
        record.update(action="invalid")
        return previous,record
    record.update(action="unchanged",witnesses=hard or soft)
    if not hard and (len(pairs)<5 or len(soft)<2):
        return previous,record
    candidates=list(start_edits(base,key))
    if not hard:
        candidates.extend(edits(base,shape))
    winners={}
    for source in list(dict.fromkeys(candidates))[:24]:
        clean,values,_=screen(source,probes+confirm,shape)
        if clean is None:
            continue
        try:
            bad,diff=check(clean)
        except ERRORS:
            continue
        if bad or (not hard and diff):
            continue
        if any(not recheck([clean,clean],q,shape,domain)[0] for q in (probes,confirm)):
            continue
        winners.setdefault(tuple(values),clean)
    record.update(action="inconclusive",signatures=len(winners))
    if len(winners)==1:
        record.update(action="interval_edit" if hard else "anchor_edit")
        return next(iter(winners.values())),record
    if hard:
        record.update(action="bound_hold")
        return None,record
    return previous,record

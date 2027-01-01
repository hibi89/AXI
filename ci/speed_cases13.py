"""R013: independent score inputs and four additional transfer tasks."""
from speed_cases12 import TEXT as OLD_TEXT,make,score,data as previous
from speed_r008 import task
from axi.transform import EVALUATOR
from axi.task import digest
import random

TEXT=dict(OLD_TEXT,
    returns="Return the sum of absolute values of only the negative numbers in amounts.",
    slots="Return a list of remainders when each serial in serials is divided by width, preserving order.",
    queue="Return how many times the next reading strictly exceeds the previous reading in samples.",
    names="Return sorted unique nonempty names after stripping whitespace. Preserve case.")


def example(n,r):
    v=r.randrange
    if n in OLD_TEXT:
        x=make(n,r)
        return x,score(n,x)
    if n=="returns":
        a=[v(-20,21) for _ in range(v(1,9))]
        return dict(amounts=a),-sum(min(0,k) for k in a)
    if n=="slots":
        a=[v(80) for _ in range(v(1,9))]
        w=v(2,10)
        return dict(serials=a,width=w),[divmod(k,w)[1] for k in a]
    if n=="queue":
        a=[v(9) for _ in range(v(2,11))]
        return dict(samples=a),sum(q>p for p,q in zip(a,a[1:]))
    assert n=="names"
    a=[r.choice([" A","Z ","","a"," X ","B","B "," ","A"]) for _ in range(v(2,11))]
    return dict(names=a),sorted(set(k.strip() for k in a)-{""})


def data(n):
    r=random.Random("R013-alt-"+n)
    train,_,_=previous(n) if n in OLD_TEXT else ([],[],[])
    used={digest(x) for part in previous(n) for x,y in part} if n in OLD_TEXT else set()
    from speed_cases12 import TASKS,OLD
    if n in TASKS:
        used.update(digest(x) for x in TASKS[n][2]+OLD[n][2])
    pairs=list(train)
    while len(pairs)<23:
        x,y=example(n,r)
        if digest(x) not in used:
            used.add(digest(x))
            pairs.append([x,y])
    assert len(set(digest(y) for x,y in pairs[5:11]))>1
    return pairs[:5],pairs[5:11],pairs[11:]


def spec(name,x):
    obj=task(0)
    obj.update(task_id=name+digest(x)[:10],family="backend.transform",objective=TEXT[name],
               evaluator_version=EVALUATOR,case=x)
    obj["requirements"][0].update(text=TEXT[name],acceptance_ref=EVALUATOR)
    return obj

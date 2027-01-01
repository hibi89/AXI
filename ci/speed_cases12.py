"""R012 public fixtures. Never give verification or scoring examples to the proposer."""
import random
from speed_cases11 import TASKS,expected
from speed_cases10 import TASKS as OLD
from speed_r008 import task
from axi.task import digest
from axi.transform import EVALUATOR

TEXT={name:item[0] for name,item in TASKS.items()}
TEXT.update(
 billing="Compute billable minutes after a grace period of grace minutes. Round remaining time up to the next multiple of block minutes. Return zero when minutes do not exceed grace.",
 shorts="Return the total number of missing units across bins. Each bin should have target units. Ignore surplus and do not offset one bin against another.",
 changes="Count how often consecutive values in samples are different. Return zero for an empty list or one sample.",
 packing="Return a list of batch sizes when quantity items are packed in groups of capacity. Include a final smaller positive remainder only when needed.",
 alerts="Return the zero-based indexes of samples strictly below low or strictly above high, in order.",
 discount="Return the final integer price after subtracting a discount of rate percent rounded DOWN to integer units. The discount cannot exceed cap units.",
 readings="Return a list with each sample clamped to the inclusive interval from low to high, preserving order.",
 prefix="Return the first maximum nonempty stripped tags in order, lowercased. Keep duplicates. maximum can be zero.")


def make(name,r):
    v=r.randrange
    if name=="parcel":
        return dict(items=v(120),size=v(1,14))
    if name in ("labels","prefix"):
        words=[r.choice(["","  ","A"," B "," a","Blue","c ","C"," z","D"]) for _ in range(v(1,10))]
        return dict(labels=words) if name=="labels" else dict(tags=words,maximum=v(6))
    if name=="stock":
        return dict(levels=[v(25) for _ in range(v(1,7))],target=v(1,21),pack=v(1,9))
    if name=="alarm":
        return dict(readings=[v(-5,12) for _ in range(v(1,10))],limit=v(-3,9))
    if name=="billing":
        return dict(minutes=v(130),grace=v(38),block=v(1,18))
    if name=="shorts":
        return dict(bins=[v(19) for _ in range(v(1,7))],target=v(1,16))
    if name=="changes":
        return dict(samples=[v(4) for _ in range(v(11))])
    if name=="packing":
        return dict(quantity=v(45),capacity=v(1,12))
    if name=="discount":
        return dict(price=v(5,1100),rate=v(1,81),cap=v(3,230))
    return dict(samples=[v(-10,24) for _ in range(v(1,11))],low=v(-6,3),high=v(5,20))


def score(name,x):
    if name in TASKS:
        return expected(name,x)
    if name=="billing":
        m=0
        while m+x["grace"]<x["minutes"]:
            m+=x["block"]
        return m
    if name=="shorts":
        return sum(x["target"]-v for v in x["bins"] if v<x["target"])
    if name=="changes":
        return sum(a!=b for a,b in zip(x["samples"],x["samples"][1:]))
    if name=="packing":
        n=x["quantity"]
        result=[]
        while n:
            k=min(n,x["capacity"])
            result.append(k)
            n-=k
        return result
    if name=="discount":
        discount=divmod(x["price"]*x["rate"],100)[0]
        return x["price"]-min(x["cap"],discount)
    if name=="prefix":
        return [s.strip().lower() for s in x["tags"] if s.strip()][:x["maximum"]]
    if name=="alerts":
        return [i for i,n in enumerate(x["samples"]) if not x["low"]<=n<=x["high"]]
    assert name=="readings"
    return [x["low"] if n<x["low"] else x["high"] if n>x["high"] else n for n in x["samples"]]


def data(name):
    r=random.Random("r012-v1-"+name)
    prior=TASKS[name][2]+OLD[name][2] if name in TASKS else []
    seen=set(map(digest,prior))
    pairs=[]
    if prior:
        pairs.append([prior[0],score(name,prior[0])])
    while len(pairs)<23:
        x=make(name,r)
        if digest(x) in seen:
            continue
        seen.add(digest(x))
        pairs.append([x,score(name,x)])
    assert len(set(digest(x) for x,y in pairs))==23
    assert len(set(digest(y) for x,y in pairs[5:11]))>1
    return pairs[:5],pairs[5:11],pairs[11:]


def spec(name,x):
    obj=task(0)
    obj.update(task_id=name+digest(x)[:10],family="backend.transform",objective=TEXT[name],
               evaluator_version=EVALUATOR,case=x)
    obj["requirements"][0].update(text=TEXT[name],acceptance_ref=EVALUATOR)
    return obj

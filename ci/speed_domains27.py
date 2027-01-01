"""New R027 contracts. No labelled examples."""
import random
from axi.task import digest
N=("integers",0,15)
TASKS={
 "dispatch": ("A site receives one delivery on days divisible by a or b or both. Count delivery days after zero through day end inclusive. A day is counted only once.","count",dict(a=(1,13),b=(1,15),end=(1,150))),
 "necklace": ("Given red red beads and blue blue beads, how many complete sets can be built if each set requires one bead of each color and a third bead of either color?","count",dict(red=(0,150),blue=(0,140))),
 "battery": ("A device starts with charge units and consumes drain units on each cycle. At the end of each cycle it recovers one unit. Return the maximum number of complete cycles possible. It must have at least drain units before starting each cycle.","count",dict(charge=(0,210),drain=(2,36))),
 "hills": ("Count the strict local peaks in heights. Only an interior position greater than both immediate neighbors is a peak.","count",dict(heights=N)),
 "sleeves": ("A record collection is stored in cases of size slots each. Return the number of empty slots in the last case after storing records records. Zero records requires no cases.","count",dict(size=(1,23),records=(0,215))),
 "keys": ("Count how many unordered pairs of different positions in keys contain equal values. Each pair counts once.","count",dict(keys=("integers",0,6))),
 "fence": ("An open straight path of length distance must have a post at each endpoint. Distance between consecutive posts cannot exceed gap. Return the minimum total posts needed.","count",dict(distance=(1,230),gap=(1,24))),
 "warehouse": ("The list boxes contains weights in loading order. Load boxes until the next one would exceed capacity, then stop completely. Return the number loaded.","count",dict(boxes=N,capacity=(0,60))),
}

def inputs(name,seed,count,edges=False,exclude=()):
    rng=random.Random(seed+name)
    domain=TASKS[name][2]
    seen=set(exclude)
    batch=[]
    for attempt in range(10000):
        x={}
        for key,d in domain.items():
            if type(d[0]) is int:
                lo,hi=d
                x[key]=rng.choice([lo,hi,lo+1,hi-1]) if edges and attempt<12 else rng.randint(lo,hi)
            else:
                k=attempt%6 if edges and attempt<12 else rng.randrange(0,15)
                items=[rng.choice(d[1:]) if d[0]=="words" else rng.randint(*d[1:]) for _ in range(k)]
                if k and attempt%4==1:
                    items=[items[0]]*k
                x[key]=items
        code=digest(x)
        if code not in seen:
            seen.add(code)
            batch.append(x)
        if len(batch)==count:
            return batch
    raise ValueError("insufficient unique inputs")

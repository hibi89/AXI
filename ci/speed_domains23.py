"""Independent replication for the frozen R022 implementation."""
import random
from axi.task import digest
N=("integers",-16,25)
TASKS={
 "elevator": ("An elevator starts at floor zero and makes signed moves in trips. Return the highest floor visited including the initial floor.","count",dict(trips=N)),
 "clamp": ("Audio samples are in wave. Return a list with each value clipped to the inclusive range from -limit to limit, preserving order.","ints",dict(wave=N,limit=(1,18))),
 "shutter": ("A camera takes a frame at time start and every period seconds thereafter. How many frames have been taken up to and including time stop? There are none before start.","count",dict(start=(0,120),period=(1,19),stop=(0,320))),
 "barter": ("Every group of rate empty bottles can be exchanged for one full bottle which is immediately consumed and becomes empty. Starting with empties empty bottles, return total drinks obtained.","count",dict(empties=(0,180),rate=(2,15))),
 "badge": ("Each badge in ids has a numeric label. Return the number of distinct labels that occur exactly twice.","count",dict(ids=("integers",0,9))),
 "stairs": ("A robot can climb up to stride stairs per jump. Return the minimum number of jumps to go up rise stairs then down fall stairs, with a compulsory stop at the top.","count",dict(stride=(1,16),rise=(0,75),fall=(0,75))),
 "stream": ("Split stream values into consecutive nonoverlapping groups of length width and return their sums as a list. Discard the incomplete final group.","ints",dict(stream=N,width=(1,6))),
 "balance": ("Return the smallest number of unit transfers between two piles left and right to make their sizes differ by at most one. One transfer moves a unit from one pile to the other.","count",dict(left=(0,180),right=(0,180))),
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

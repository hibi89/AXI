"""R025: eight held-back task definitions. No hand-written validators."""
import random
from axi.task import digest

N=("integers",-20,27)
TASKS={
 "thermostat": ("A thermostat has inclusive settings low to high. Each requested setting in requests below low becomes low and each above high becomes high. Return the number of requests that change.","count",dict(requests=N,low=(-15,-1),high=(1,19))),
 "podium": ("Return the second highest distinct height in heights. Return zero if fewer than two distinct heights are present.","int",dict(heights=N)),
 "beacon": ("Two beacons flash every a and b seconds respectively, starting together at zero. Return how many times both flash simultaneously after zero through second end inclusive.","count",dict(a=(1,12),b=(1,12),end=(1,180))),
 "relay": ("Each runner in times has a duration in milliseconds. Return a list of the difference of each duration from the fastest duration in original order. Return an empty list if there are no runners.","ints",dict(times=("integers",1,60))),
 "paper": ("A rectangular sheet with sides a and b is cut into individual unit squares. Each straight cut divides only one existing piece into two. Return the minimum number of cuts needed.","count",dict(a=(1,48),b=(1,48))),
 "tunnel": ("A train of length train travels at speed units per second through a tunnel of length tunnel. Return the number of whole seconds needed until the rear has exited, rounding up from the instant the front enters.","count",dict(train=(1,90),tunnel=(1,160),speed=(1,24))),
 "pixels": ("A monochrome row of pixels contains zeros and ones. Return a list of zero-based positions of ones which have no adjacent one. Missing neighbors count as zero.","ints",dict(pixels=("integers",0,1))),
 "museum": ("An exhibit has a fixed number of visitors in each time slot in visitors. Return the maximum total visitors of any two consecutive slots. Return zero if fewer than two slots exist.","count",dict(visitors=("integers",0,35))),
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

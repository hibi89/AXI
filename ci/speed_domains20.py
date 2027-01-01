"""Unseen R020 contracts. No example outputs or per-contract checkers."""
import random
from axi.task import digest

N=("integers",-12,20)
TASKS={
 "echo": ("The readings of an echo sensor are in samples. Return the sum of absolute differences between each consecutive pair. Fewer than two samples gives zero.","count",dict(samples=N)),
 "lens": ("The list powers gives lens powers. Return a list containing their cumulative totals in original order, one total after each lens.","ints",dict(powers=N)),
 "ink": ("A print starts with ink units. Each full page consumes cost units. Return the ink remaining after printing the maximum possible whole pages.","count",dict(ink=(0,480),cost=(1,37))),
 "drones": ("A drone moves from coordinate (a,b) to (c,d). A step can change each coordinate by at most one, including both at once. Return the minimum steps needed.","count",dict(a=(-30,30),b=(-30,30),c=(-30,30),d=(-30,30))),
 "mosaic": ("For a rectangular tile of width w and height h in cells, count cells on its outer border. Count each corner just once, even for single row or column tiles.","count",dict(w=(1,40),h=(1,40))),
 "music": ("For a sequence of pitches, return the number of pairs of positions i before j where pitches[i] is strictly greater than pitches[j].","count",dict(pitches=N)),
 "festival": ("For each contestant score in scores return its competition rank in original order. Highest is rank one. Ties share rank and skip the following places.","ints",dict(scores=N)),
 "mirror": ("Return the minimum number of individual sign edits to turn a list signs into a palindrome. Each edit replaces one integer by any integer.","count",dict(signs=N)),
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

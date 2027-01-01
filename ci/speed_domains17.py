"""R017. Task descriptions and input domains only. No labelled examples."""
import random
from axi.task import digest

# Domain tuple: inclusive integer bounds, or bounded list of the given type.
N=("integers",-9,15)
S=("words","  ","Alpha"," a","A ","B","xyz","beta"," c ","X","X "," Z","a","ab","abc")
TASKS={
 "parcel":("Count the extra crates for items items with size units per crate. Round up any partial crate. The first two crates are free. Do not return a negative count.","count",dict(items=(0,250),size=(1,18))),
 "billing":("Ignore the first grace minutes, then charge for every started block of block minutes. Return the number of charged minutes for minutes minutes, not the number of blocks.","count",dict(minutes=(0,290),grace=(0,45),block=(1,25))),
 "packing":("Return a list of batch sizes when quantity units are packed in groups of capacity. Include a final smaller positive remainder only if necessary.","ints",dict(quantity=(0,80),capacity=(1,17))),
 "stock":("For each current level in levels return the units needed to reach at least target. Order only whole multiples of pack, and order zero when already at target or above.","ints",dict(levels=("integers",0,50),target=(1,45),pack=(1,12))),
 "names":("Strip surrounding whitespace from each of names. Drop empty strings, deduplicate and return sorted unique names with case preserved.","strings",dict(names=S)),
 "type":("How many complete glyphs of width glyph fit in a line of span pixels when adjacent glyphs are separated by space pixels? No outer spaces.","count",dict(glyph=(1,33),span=(0,550),space=(0,12))),
 "streak":("Return the longest run length of equal consecutive values in data. Empty input has length zero.","count",dict(data=("integers",0,2))),
 "wrap":("Turn a compass heading bearing by a signed number of degrees delta. Return the new heading in the range 0 through 359.","count",dict(bearing=(0,359),delta=(-1080,1080))),
 "loss":("Return all 0-based positions where the current measurement in data has fallen by at least threshold from the immediately preceding measurement. Ignore the first.","ints",dict(data=N,threshold=(1,9))),
 "seats":("Seat numbers start at 1, in rows of width seats. Return the 1-based column number of seat.","count",dict(width=(1,30),seat=(1,800))),
 "silent":("Return the number of adjacent pairs in data in which both values are zero. Overlapping pairs count separately.","count",dict(data=("integers",-1,1))),
 "dedup":("From codes keep only the last occurrence of each exact string. Return the surviving strings in their original order, preserving whitespace and case.","strings",dict(codes=S)),
 "overlap":("Intervals start at a and b and have lengths u and v respectively. Return the number of units they overlap, zero if they only touch or are disjoint.","count",dict(a=(-15,20),b=(-15,20),u=(0,32),v=(0,32))),
 "median":("Return the lower median of data. For even length return the smaller middle item. Return zero for an empty list.","int",dict(data=N))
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

"""R014. Scoring functions never supply expressions to the repair engine."""
import random
from speed_cases13 import TEXT as PRIOR,example,data as old_data
from speed_cases12 import TASKS,OLD,data as older
from speed_r008 import task
from axi.transform import EVALUATOR
from axi.task import digest

REGRESSION=("parcel","billing","packing","stock","names")
TEXT={k:PRIOR[k] for k in REGRESSION}
TEXT.update(
 audio="Return the minimum whole number of samples covering duration milliseconds at rate samples per second. Round partial samples upward.",
 robot="A rover travels on an unobstructed square grid from (x1,y1) to (x2,y2). Return the minimum number of horizontal or vertical unit moves.",
 image="Return the number of bytes in an uncompressed raster with width by height pixels and channels bytes per pixel. There is no padding.",
 clock="Start and finish are minutes after midnight, named start and finish. Return elapsed minutes forward to finish, crossing midnight if needed. Equal times mean zero.",
 typography="A line of usable width span pixels holds fixed-width glyphs of width glyph pixels. A gap of space pixels separates adjacent glyphs. Return the maximum number of complete glyphs.",
 tournament="Return the difference between home and away scores, home minus away. Each win earns 3 points and each draw earns 1. Use homewins, homedraws, awaywins, awaydraws.",
 matrix="Transpose a nonempty rectangular matrix of integers named grid. Return a list of columns, each a list in original row order.",
 curriculum="Return the integer floor of the weighted mean of theory and practice scores with positive weights a and b respectively.")


def new_pair(n,r):
    v=r.randrange
    if n in REGRESSION:
        return example(n,r)
    if n=="audio":
        d,h=v(0,2300),r.choice([8000,11025,16000,22050,44100,48000])
        q,m=divmod(d*h,1000)
        return dict(duration=d,rate=h),q+int(bool(m))
    if n=="robot":
        a,b,c,d=[v(-90,91) for _ in range(4)]
        return dict(x1=a,y1=b,x2=c,y2=d),max(a,c)-min(a,c)+max(b,d)-min(b,d)
    if n=="image":
        x,y,z=v(1,2049),v(1,1025),v(1,5)
        return dict(width=x,height=y,channels=z),sum([x*z]*y)
    if n=="clock":
        a,b=v(1440),v(1440)
        return dict(start=a,finish=b),b-a if b>=a else 1440-a+b
    if n=="typography":
        s,g,p=v(350),v(1,31),v(10)
        k=0
        while (k+1)*g+k*p<=s:
            k+=1
        return dict(span=s,glyph=g,space=p),k
    if n=="tournament":
        a,b,c,d=[v(18) for _ in range(4)]
        return dict(homewins=a,homedraws=b,awaywins=c,awaydraws=d),sum([3]*a+[1]*b)-sum([3]*c+[1]*d)
    if n=="matrix":
        m=v(1,6)
        grid=[[v(-9,10) for _ in range(m)] for _ in range(v(1,5))]
        return dict(grid=grid),[list(t) for t in zip(*grid)]
    assert n=="curriculum"
    a,b,x,y=v(1,10),v(1,10),v(101),v(101)
    return dict(a=a,b=b,theory=x,practice=y),sum([x]*a+[y]*b)//(a+b)


def data(n):
    rng=random.Random("R014-independent-"+n)
    pairs=[]
    used=set()
    if n in REGRESSION:
        pairs=list(old_data(n)[0])
        used.update(digest(x) for part in old_data(n) for x,y in part)
        if n!="names":
            used.update(digest(x) for part in older(n) for x,y in part)
        if n in TASKS:
            used.update(digest(x) for x in TASKS[n][2]+OLD[n][2])
    # Diagnostic examples include boundaries; none are reused for scoring.
    boundaries={
       "parcel":[(dict(items=2*s+k,size=s),int(k>0)) for s in (21,23) for k in (-1,0,1)],
       "billing":[(dict(minutes=47+k,grace=47,block=13),max(0,((k+12)//13)*13)) for k in (-1,0,1,12,13,14)],
       "packing":[(dict(quantity=k,capacity=14),[14]*(k//14)+([k%14] if k%14 else [])) for k in (0,1,13,14,15,28)],
       "stock":[(dict(levels=[28,29,30,31,32],target=30,pack=k),[((2+k-1)//k)*k,k,0,0,0]) for k in (1,2,3,5)],
       "names":[(dict(names=["foo ","  Foo","foo","  ","bar","foo"]),["Foo","bar","foo"])],
       "clock":[(dict(start=680,finish=680),0),(dict(start=1439,finish=0),1)],
       "audio":[(dict(duration=0,rate=44100),0),(dict(duration=1,rate=44100),45)],
       "typography":[(dict(span=12,glyph=5,space=2),2),(dict(span=4,glyph=5,space=3),0)]
    }
    # Preserve a random first example on new contracts.
    if not pairs:
        x,y=new_pair(n,rng)
        used.add(digest(x))
        pairs.append([x,y])
    for x,y in boundaries.get(n,[]):
        if digest(x) not in used:
            used.add(digest(x))
            pairs.append([x,y])
    while len(pairs)<43:
        x,y=new_pair(n,rng)
        if digest(x) not in used:
            used.add(digest(x))
            pairs.append([x,y])
    assert len({digest(x) for x,y in pairs})==43
    assert len({digest(y) for x,y in pairs[15:23]})>1
    return pairs[:15],pairs[15:23],pairs[23:]


def spec(name,x):
    obj=task(0)
    obj.update(task_id=name+digest(x)[:10],family="backend.transform",objective=TEXT[name],
               evaluator_version=EVALUATOR,case=x)
    obj["requirements"][0].update(text=TEXT[name],acceptance_ref=EVALUATOR)
    return obj

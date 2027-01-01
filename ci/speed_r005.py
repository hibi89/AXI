"""SPEED-01 R005. Tune on synthetic requests, then time disjoint real-file replays."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from speed_r001 import (emit, make, selection, prepare, faults, mission, PROJECTS,
                         Index, symbols, inspect, policy, clock, TemporaryDirectory,
                         ProcessPoolExecutor)
import random, platform, shutil
from collections import Counter
from speed_router import ARMS
import mission_scope
from unittest.mock import patch

PATTERNS=("repeat","noise","switch","random","hot","scan","phases")
MODES=("base","guard","guard2","cycle","guardF","duo","auto")
N=112


def sequence(kind,names,seed):
    rng=random.Random(seed)
    a=list(names)
    rng.shuffle(a)
    p=(5,7,9,11,13)[seed%5]
    seq=[]
    for i in range(N):
        name=a[i%p]
        if kind=="noise" and rng.random()<.15 or kind=="random":
            name=rng.choice(a)
        if kind=="switch" and i>=N//2:
            name=a[-1-i%6]
        if kind=="hot":
            name=rng.choice(a[:3] if rng.random()<.85 else a)
        if kind=="scan":
            name=a[3+i%10] if i%4==3 else a[i%3]
        if kind=="phases" and (i//28)%2:
            name=rng.choice(a[-3:])
        seq.append(name)
    return seq


def trace(root):
    # Observe the real planner. Only record allowed Python filenames.
    keys=[]
    original=mission_scope.read
    def record(name):
        if not keys or keys[-1]!=name:
            keys.append(name)
    def tracked(folder,name):
        if name.endswith(".py"):
            record(folder.name+"/"+name)
        return original(folder,name)
    def profiler(frame,event,arg):
        if event=="call":
            n=frame.f_globals.get("__name__")
            if n in ("axi.task","axi.repair","mission_scope","mission_plan"):
                record(n.split(".")[-1]+".py")
    with patch("mission_scope.read",tracked):
        sys.setprofile(profiler)
        try:
            for p in "BA":
                view=inspect(root/p,policy(p,1,["read","propose","verify"]),
                    "거래처마다 전표 번호를 따로 세 줘",identity="vendor_receipt",unit="cents",conflict="hold")
                assert view["decision"]=="DRAFT"
        finally:
            sys.setprofile(None)
    assert all(p+"/"+PROJECTS[p][0] in keys for p in "AB")
    emit(case="trace",order=keys)
    return keys


def bench(root,names,pool,choices):
    order=trace(root)
    extra=("mission_scope.py","mission_plan.py")
    for n in extra:
        shutil.copyfile(ROOT/"ci"/n,root/n)
    allowed=names+extra
    expected={n:symbols((root/n).read_text(encoding="utf8")) for n in allowed}
    modes=MODES+("four",)
    count=0
    for t in range(16):
        for kind in (*PATTERNS,"planner"):
            seq=sequence(kind,names,31000+t) if kind!="planner" else order
            rows={}
            for mode in modes[t%8:]+modes[:t%8]:
                config=mode if mode in ("base","guard","guard2","guardF") else choices[mode]
                start=clock()
                idx=Index(root,allowed,pool,config)
                for k in seq:
                    assert idx.lookup(k)==expected[k] and len(idx.cache)<=4
                idx.close()
                us=round((clock()-start)/1000)
                assert not idx.stats["sent"] and idx.sel.misses+idx.stats["cache"]==len(seq)
                r=idx.guard or idx.router
                rows[mode]=[us,idx.sel.misses,r.switches if r else 0,dict(r.routes) if r else {}]
                count+=len(seq)
            emit(case=kind,trial=t,rows=rows)
    emit(case="complete",requests=count,wrong=0)


def stress(names):
    from speed_router import Guard
    for kind in (*PATTERNS,"bursts","drift","near"):
        totals=Counter()
        worst=Counter()
        for t in range(70000,70100):
            rand=random.Random(t)
            a=list(names)
            rand.shuffle(a)
            seq=(sequence(kind,names,t) if kind in PATTERNS else
                 [a[(i//7+rand.randrange(4))%13] for i in range(N)] if kind=="drift" else
                 [a[i%5 if rand.random()<.8 else rand.randrange(13)] for i in range(N)] if kind=="near" else
                 [a[i%13 if i%22<9 else rand.randrange(3)] for i in range(N)])
            misses={}
            for arm in ("base","guard","guard2","guardF"):
                g=Guard(arm)
                keys=[]
                hist=[]
                n=0
                for k in seq:
                    hist.append(k)
                    if k in keys:
                        keys.remove(k)
                    else:
                        n+=1
                    keys.append(k)
                    if len(keys)>4:
                        keys.remove(keys[0] if arm=="base" else g.evict(keys,hist))
                misses[arm]=n
                totals[arm]+=n
                worst[arm]=max(worst[arm],n-misses["base"])
        emit(case="stress",kind=kind,misses=dict(totals),max_extra=dict(worst))


def main():
    assert __debug__
    emit(case="env",os=sys.platform,python=platform.python_version())
    with TemporaryDirectory() as tmp:
        root=Path(tmp)/"public"
        root.mkdir()
        names=make(root)
        choices={"auto":(ARMS[:3],16,0),"four":(ARMS,16,0),"duo":(ARMS[:2],8,1),"cycle":(("cycle",),8,0)}
        stress(names)
        selection()
        with ProcessPoolExecutor(max_workers=1) as pool:
            import speed_r001
            def routed(*args):
                return Index(*args[:-1],"guard")
            with patch.object(speed_r001,"Index",routed):
                faults(root,names,pool)
                mission(root,pool,tmp,names)
            bench(root,names,pool,choices)


if __name__=="__main__":
    main()

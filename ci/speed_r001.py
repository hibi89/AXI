"""SPEED-01 R003. Hosted CPU test of real AXI modules plus pinned settlement fixtures."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
import csv,io,os,json,platform,shutil,random,hashlib,math
from concurrent.futures import ProcessPoolExecutor
from tempfile import TemporaryDirectory
from time import perf_counter_ns as clock
from unittest.mock import patch
from axi.repair import PROJECTS
from mission_seed import seed,files
from mission_plan import edited,inspect,policy
from mission_runner import build,execute
from speed_index import Index,symbols,prepare,Selector
from mission_scope import snapshot,layout
from collections import Counter

MODES=("base","mru","keepH","keepM","M")
NAMES=tuple(n+".py" for n in "arms assets backend bench evaluate expression lesson_bridge paired preview repair task".split())

def emit(**row):
    print("R001 "+json.dumps(row,sort_keys=True),flush=True)

def make(root):
    for name in NAMES:
        (root/name).write_bytes((ROOT/"src"/"axi"/name).read_bytes())
    for p in "AB":
        dest=root/p
        seed(dest,p)
    return NAMES+("A/settle.py","B/lib/reconcile.py")

def render(p,rows):
    if p=="A":
        buf=io.StringIO(newline="")
        w=csv.writer(buf,lineterminator="\n")
        w.writerow(["vendor","receipt","cents"])
        w.writerows(rows)
        return {"input.csv":buf.getvalue().encode()}
    return {"imports/invoices.json":json.dumps([dict(shop=v,ref=r,minor=n) for v,r,n in rows]).encode()}

def mission(root,pool,tmp,names):
    data=json.loads((ROOT/"docs/settlement_cases.v1.json").read_bytes())
    lib=build(tmp) if sys.platform=="linux" else None
    for p in "AB":
        folder=root/p
        code=PROJECTS[p][0]
        idx=Index(root,names,pool,"keepM")
        # Put both programs in a real sequence before asking the plan for this target.
        target=p+"/"+code
        seq=[target,*names[:8]]
        for i in range(90):
            idx.lookup(seq[i%9])
        entry=idx.lookup(target,last=True)
        assert ("settle" if p=="A" else "reconcile") in {z[0] for z in entry}
        idx.close()
        ctx=policy(p,1,["read","propose","verify"])
        before=snapshot(folder,p,layout(p))
        view=inspect(folder,ctx,"거래처마다 전표 번호를 따로 세 줘",identity="vendor_receipt",unit="cents",conflict="hold")
        assert view["decision"]=="DRAFT" and not view["effects"]
        proposal=edited(p)[code]
        assert any(c["file"]==code and c["after"]==hashlib.sha256(proposal.encode()).hexdigest() for c in view["changes"])
        obs={}
        if lib:
            for row in data["cases"]:
                key=row["id"]
                label=row["expected"]
                expected=[label["status"],label["total_cents"],label["count"]]
                inp=render(p,data["inputs"][row["input"]])
                pair=[]
                for stage,src in (("original",before["files"][code]),("revised",proposal)):
                    status,out=execute(lib,dict(inp,**{code:src.encode()}),p,stage)
                    assert status=="DONE"
                    pair.append(out)
                assert pair[int(row["identity"]=="vendor_receipt")]==expected,(p,key,pair)
                if key in ("D01","D07"):
                    assert pair[1]==expected
                obs[key]=pair
            assert obs["D03"]==[["OK",150,2],["OK",250,3]]
        assert snapshot(folder,p,layout(p))==before
        emit(case="mission",project=p,plan=view["decision"],execution="PASS" if lib else "NOT_RUN_linux_only",
             pairs=obs,stats=dict(idx.stats),original_unchanged=True)

def reject(fn):
    try:
        fn()
    except (ValueError,PermissionError,FileNotFoundError):
        return
    raise AssertionError("did not stop")

def faults(root,names,pool):
    path=root/"temp.py"
    path.write_bytes(b"def abc(): return 1\n")
    idx=Index(root,["temp.py",*names],pool,"keepM")
    assert idx.lookup("temp.py")[0][0]=="abc"
    path.write_bytes(b"def xyz(): return 1\n")
    assert idx.lookup("temp.py")[0][0]=="xyz"
    reject(lambda:idx.lookup("../temp.py"))
    idx.work=pool.submit(prepare,root,"temp.py")
    idx.work.result(timeout=10)
    path.write_bytes(b"def run(): return 1\n")
    assert idx.lookup("temp.py")[0][0]=="run"
    path.unlink()
    reject(lambda:idx.lookup("temp.py"))
    path.write_bytes(b"def new(): return 1\n")
    def racing(s):
        path.write_bytes(b"def mod(): return 1\n")
        return symbols(s)
    with patch("speed_index.symbols",racing):
        reject(lambda:idx.lookup("temp.py"))
    assert idx.lookup("temp.py")[0][0]=="mod"
    idx.work=pool.submit(prepare,root,"deleted.py")
    assert idx.lookup("temp.py")[0][0]=="mod" and idx.stats["invalidated"]==1
    reject(lambda:idx.lookup("deleted.py"))
    idx.close()
    reject(lambda:idx.lookup("temp.py"))
    emit(case="faults",checks=9,missed=0)

def schedule(kind,names,t):
    rand=random.Random(101000+t)
    a=list(names)
    rand.shuffle(a)
    order=a[:[7,9,11][t%3]]
    seq=[]
    for i in range(160):
        v=order[i%len(order)]
        if kind=="switch" and i>=80:
            v=a[-(i%6)-1]
        if kind=="random" or (kind=="noise" and rand.random()<.10):
            v=rand.choice(a)
        seq.append(v)
    return seq

def bench(root,names,pool):
    expected={n:symbols((root/n).read_text(encoding="utf8")) for n in names}
    emit(case="manifest",files={n:(root/n).stat().st_size for n in names})
    for t in range(30):
        for kind in ("repeat","noise","switch","random"):
            seq=schedule(kind,names,t)
            rows={}
            for m in MODES[t%5:]+MODES[:t%5]:
                start=clock()
                idx=Index(root,names,pool,m)
                latency=[]
                for step,name in enumerate(seq):
                    tick=clock()
                    value=idx.lookup(name,last=step==len(seq)-1)
                    assert value==expected[name],(m,name)
                    assert len(idx.cache)<=4
                    latency.append(clock()-tick)
                idx.close()
                elapsed=clock()-start
                stats,sel=idx.stats,idx.sel
                if m in ("keepH","keepM","mru"):
                    assert not stats["sent"] and not stats["use"]
                assert stats["cache"]+stats["use"]+sel.misses==160
                rows[m]=[round(elapsed/1000),round(latency[0]/1000),round(sorted(latency)[151]/1000),
                         round(stats["read_ns"]/1000),round(sel.miss_ns/1000),round(sel.analysis/1000),
                         stats["bytes"],stats["sent"],stats["use"],sel.misses,dict(sel.calls),stats["decisions"],stats["bypass"]]
            emit(case=kind,trial=t,rows=rows)

def selection():
    from speed_index import simple,correlation,spectral
    x=[i%11 for i in range(64)]
    assert simple(x)==correlation(x)==spectral(x)==11
    for expected,answers in (("H",[11,0,0]),("HJ",[0,11,0]),("HJI",[0,0,11])):
        seen=[]
        def forced(label,n):
            def call(_):
                seen.append(label)
                return n
            return call
        sel=Selector("M")
        with patch("speed_index.simple",forced("H",answers[0])),patch("speed_index.correlation",forced("J",answers[1])),patch("speed_index.spectral",forced("I",answers[2])):
            for v in x:
                sel.step(v)
        assert "".join(seen)==expected
        assert sel.predict() is None
        for i in range(64,80):
            sel.step(i%11)
        assert sel.predict()==80%11
        for i in range(8):
            sel.step(100+i)
        assert sel.predict() is None
    emit(case="selector",paths=["H","HJ","HJI"],rejected_on_shift=True)

def main():
    assert __debug__
    with TemporaryDirectory() as tmp:
        root=Path(tmp)/"public"
        root.mkdir()
        names=make(root)
        emit(case="env",os=sys.platform,python=platform.python_version(),cpu=os.cpu_count(),
             disk_mb=shutil.disk_usage(root).free//1048576,gpu="NOT_RUN",model_calls=0)
        selection()
        with ProcessPoolExecutor(max_workers=1) as pool:
            tick=clock()
            pool.submit(prepare,root,names[0]).result(timeout=25)
            emit(case="pool",start_us=(clock()-tick)//1000)
            faults(root,names,pool)
            mission(root,pool,tmp,names)
            bench(root,names,pool)
    emit(case="complete",requests=96000,wrong=0)

if __name__=="__main__":
    main()

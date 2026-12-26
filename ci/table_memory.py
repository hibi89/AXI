"""Paired end-to-end lookup under the same file and query bounds."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import os
import subprocess
import sys
import time
import tracemalloc
import zipfile

ROOT=Path(__file__).resolve().parents[1]
BUNDLES={"before":("AXI-4872bbd.zip","865a3c17bb074e51cb4528315601aa58d8e6e13edd78c22aa86ec706e7068842"),
         "after":("AXI-ebd2a12.zip","82efdd734348220091c6c27d321aa46a657011004448afcc577ab0c6d2bee643")}


def stop(event,args):
    if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
        os._exit(98)


def make(folder,kind):
    paths=[]
    q="id=X -> name"
    for i in range(1 if kind=="small" else 8):
        path=folder/f"data{i}.csv"
        if kind=="small":
            data="id,name\nX,손전등\n".encode()
        else:
            limit=524288
            head=b"id,name\n"
            first=b'X,"Lamp,blue"\n' if kind=="quoted" else b"X,value000000\n"
            count=(limit-len(head))//len(first)
            if kind=="unique":
                data=head+b"".join(f"X,value{i*count+j:06d}\n".encode() for j in range(count))
            else:
                data=head+first*count
            if kind=="late" and i==7:
                data=data[:-len(first)]+b"X,value999999\n"
            if kind=="broken" and i==7:
                data=data[:-len(first)]+b"Z,extra,value\n"
            if kind=="miss":
                q="id=Y -> name"
            assert limit-32<=len(data)<=limit
        path.write_bytes(data)
        paths.append(path.name)
    return q,paths


def run(target,q,files,mode,pin):
    sys.path.insert(0,target)
    from axi import model
    from axi.task import digest
    assert str(model.__file__).startswith(target)
    sys.addaudithook(stop)
    model.Ollama.generate=lambda *a,**kw:os._exit(97)
    import csv
    if mode=="memory":
        tracemalloc.start()
    start=time.perf_counter_ns()
    r=model.offline_ask(q,files,recheck=pin or None)
    elapsed=time.perf_counter_ns()-start
    peak=tracemalloc.get_traced_memory()[1] if tracemalloc.is_tracing() else None
    if peak is not None:
        tracemalloc.stop()
    assert r["model_calls"]==0 and r["rechecked"]==bool(pin)
    print(json.dumps(dict(receipt=r["input_receipt"],result=digest(r),status=r["status"],
                          reason=r.get("reason"),matches=r.get("matches"),value=r.get("answer"),
                          ms=elapsed/1e6,peak=peak)))


def compare(folder,targets,kind):
    q,files=make(folder,kind)
    data={k:[] for k in targets}
    receipt={}
    for step in range(6):
        mode="memory" if step==5 else "time"
        for arm in list(targets)[::1 if step%2==0 else -1]:
            other="before" if arm=="after" else "after"
            cmd=[sys.executable,"-I","-B","-X","utf8",str(Path(__file__).resolve()),
                 str(targets[arm]),q,mode,receipt[other] if step==5 else "",*files]
            p=subprocess.run(cmd,cwd=folder,capture_output=True,timeout=150)
            if p.returncode:
                raise RuntimeError(p.stderr[-800:])
            r=json.loads(p.stdout)
            receipt[arm]=r["receipt"]
            data[arm].append(r)
    assert len(set(receipt.values()))==1
    before,after=data.values()
    assert all(x["result"]==y["result"] for x,y in zip(before,after))
    expected={"unique":"conflicting_values","late":"conflicting_values",
              "broken":"table_format","miss":"key_not_found"}.get(kind)
    assert before[0]["reason"]==expected
    if expected is None:
        assert before[0]["status"]=="LOCAL_VALUE"
    result=dict(kind=kind,input=before[0]["receipt"],result=before[0]["result"],
                verified=before[5]["result"],matches=before[0]["matches"],reason=expected,
                files=len(files),size=sum((folder/p).stat().st_size for p in files))
    for key,rows in data.items():
        assert len({x["result"] for x in rows[:5]})==1 and rows[-1]["peak"]>0
        result[key]=dict(ms=[x["ms"] for x in rows[:5]],peak=rows[-1]["peak"])
    print("TABLE_PROFILE",json.dumps(result),flush=True)


if __name__=="__main__":
    assert sys.flags.optimize==0
    if len(sys.argv)>1:
        run(sys.argv[1],sys.argv[2],sys.argv[5:],sys.argv[3],sys.argv[4])
    else:
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            targets={}
            for arm,(name,checksum) in BUNDLES.items():
                artifact=ROOT/"packaging"/name
                assert hashlib.sha256(artifact.read_bytes()).hexdigest()==checksum
                with zipfile.ZipFile(artifact) as z:
                    targets[arm]=Path(z.extract("axi.pyz",root/arm))
            for kind in ("small","unique","same","late","miss","quoted","broken"):
                compare(root,targets,kind)

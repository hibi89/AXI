"""Kill only our synthetic worker; resume and move a verified AXNODE workload."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import zipfile

ROOT=Path(__file__).resolve().parents[1]
ZIP=ROOT/"packaging"/"AXI-ebd2a12.zip"
SHA="82efdd734348220091c6c27d321aa46a657011004448afcc577ab0c6d2bee643"


def offline(event,args):
    if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
        os._exit(98)


def worker(target,phase,operation,steps,period):
    sys.addaudithook(offline)
    sys.path.insert(0,str(target))
    from axi import node,transform,registry,storage,model,audit
    assert str(node.__file__).startswith(str(target))
    model.Ollama.generate=lambda *a,**kw:os._exit(97)
    def case(n,k):
        return dict(prices=[n],discount=k)
    def expected(x):
        n=sum(x["prices"])
        return max(0,n-x["discount"]-(5 if 100<=n<=200 else 0))
    task=json.loads((target.parent/"fixtures/cart.json").read_bytes())
    task["case"]=case(20,3)
    task["objective"]=task["requirements"][0]["text"]="Synthetic net with a 5 unit reduction between 100 and 200"
    def execute(run,resume=False):
        return node.operate(SimpleNamespace(op="run",run_id=run,file=path,resume=resume))["events"]
    def output(run):
        return Path(".axi/workspaces",run,"out/result.json")
    def check(run,x,events):
        assert events[-1]["state"]=="COMPLETED" and sum(v["state"]=="COMPLETED" for v in events)==1
        assert events[-2]["detail"]["route"]=="AXNODE" and events[-2]["detail"]["model_calls"]==0
        raw=output(run).read_bytes()
        key=events[-1]["detail"]["artifact"]
        assert json.loads(raw)==dict(value=expected(x))
        assert hashlib.sha256(raw).hexdigest()==key and Path(".axi/objects",key).read_bytes()==raw
    if operation!="resume":
        if phase==0:
            pairs=[[x,expected(x)] for x in (case(20,3),case(1,4),case(15,3),case(143,2))]
            args=dict(band=[100,200,5])
            plan=transform.induce(task,pairs,**args)
            key=transform.induce(task,pairs,plan["evidence"],**args)["node"]
            ref=key,1,registry.search(key)[0]["sha256"]
            q=transform.review_challenge(*ref)
            result=transform.check_lesson(*ref,q,[expected(x) for x in q["cases"]],reanswers=[])
            assert result["state"]=="validated"
            registry.change(key,1,"promote","synthetic")
            path=Path(node.write_package(key,1)["file"])
        else:
            info=json.load(sys.stdin)
            key=info["node"]
            path=Path(info["file"])
            restored=storage.snapshot_check(Path(info["source"]),info["evidence"],info["authority"],restore=True)
            assert restored["status"]=="BOUND" and audit.inspect_store()["status"]=="CLEAN"
        assert node.preflight(path)["status"]=="MATCH"
        if operation=="finish":
            registry.change(key,1,"revoke","synthetic")
            assert node.preflight(path)["reason"]=="inactive_version"
            final=audit.inspect_store()
            # A retained export must be flagged after its approval is revoked.
            assert final["status"]=="HOLD" and final["packages"]==1,final["status"]
            assert final["issues"]==[dict(code="revoked_dependency",subject=path.parent.name)], [
                item["code"] for item in final["issues"]]
            print("CHAIN_FINAL",json.dumps(dict(restores=phase,revoked=True,
                 audit="HOLD",reason="revoked_dependency")),flush=True)
            return
        x=case(3000+phase,1)
        run=storage.submit(dict(task,case=x))
        Path("attempt.json").write_text(json.dumps(dict(file=str(path),node=key,run=run,case=x)),encoding="ascii")
        original=storage.publish
        record=storage.record
        def publish(root,name,data):
            if phase==0 and name=="out/result.json":
                os._exit(81)
            original(root,name,data)
            if phase==1 and name=="out/result.json":
                os._exit(82)
            if phase==2 and root.name=="objects":
                os._exit(83)
        def interrupt(db,rid,state,detail):
            record(db,rid,state,detail)
            if phase==3 and state=="COMPLETED":
                os._exit(84)
        storage.publish=publish
        storage.record=interrupt
        execute(run)
        raise AssertionError("missed exit boundary")
    info=json.loads(Path("attempt.json").read_bytes())
    path=Path(info["file"])
    key=info["node"]
    run,x=info["run"],info["case"]
    events=storage.report(run)["events"]
    assert events[-1]["state"]=="EVALUATING"
    exists=output(run).exists()
    assert exists==(phase>0)
    if exists:
        raw=output(run).read_bytes()
        assert json.loads(raw)==dict(value=expected(x))
        assert Path(".axi/objects",hashlib.sha256(raw).hexdigest()).exists()==(phase>=2)
    check(run,x,execute(run,True))
    assert audit.inspect_store()["status"]=="CLEAN"
    start=time.monotonic()
    times=[]
    p=Path("재고.csv")
    for index in range(steps+1):
        time.sleep(max(0,start+period*index-time.monotonic()))
        tick=time.monotonic()
        x=case(95+phase*32+index,2)
        run=storage.submit(dict(task,case=x))
        check(run,x,execute(run))
        p.write_bytes(f"코드,수량\n01,{expected(x)}".encode())
        ans=model.offline_ask("코드=01 -> 수량",[p])
        assert ans["answer"]==str(expected(x)) and not ans["model_calls"]
        assert model.offline_check()["basic"]
        times.append(round((time.monotonic()-tick)*1000,3))
    assert audit.inspect_store()["status"]=="CLEAN"
    snap=storage.snapshot_create()
    dst=Path("이동").resolve()
    dst.mkdir()
    moved=storage.snapshot_copy(Path(snap["folder"]).resolve(),dst,snap["evidence"],snap["authority"])
    assert moved["status"]=="COPIED"
    source=dst/moved["folder"]
    assert storage.snapshot_check(source,snap["evidence"],snap["authority"])["status"]=="VERIFIED"
    Path("transfer.json").write_text(json.dumps(dict(source=str(source),file=str(path),node=key,
        evidence=snap["evidence"],authority=snap["authority"])),encoding="ascii")
    print("CHAIN_ROW",json.dumps(dict(phase=phase,elapsed=round(time.monotonic()-start,3),ms=times,
          bytes=moved["bytes"],files=moved["files"],state=events[-1]["state"],file=exists,
          completed=1,cycles=len(times),audit="CLEAN")),flush=True)


def main(long):
    assert hashlib.sha256(ZIP.read_bytes()).hexdigest()==SHA
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        with zipfile.ZipFile(ZIP) as z:
            z.extract("axi.pyz",root)
            z.extract("fixtures/cart.json",root)
        data=b""
        for phase in range(5):
            dest=root/("작업 "+str(phase))
            dest.mkdir()
            def invoke(mode,code):
                args=[sys.executable,"-I","-B","-X","utf8",str(Path(__file__).resolve()),
                      str(root/"axi.pyz"),str(phase),mode,"15" if long else "1","60" if long else "0"]
                trial=subprocess.run(args,cwd=dest,input=data,timeout=1040)
                assert trial.returncode==code,(phase,mode,trial.returncode)
            if phase==4:
                invoke("finish",0)
                break
            invoke("interrupt",81+phase)
            invoke("resume",0)
            data=(dest/"transfer.json").read_bytes()


if __name__=="__main__":
    assert sys.flags.optimize==0
    if len(sys.argv)==6:
        worker(Path(sys.argv[1]),int(sys.argv[2]),sys.argv[3],int(sys.argv[4]),int(sys.argv[5]))
    else:
        main(sys.argv[1:]==["--long"])

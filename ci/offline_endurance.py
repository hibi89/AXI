"""Repeat offline work in a persistent process and restore into a second workspace."""
from datetime import timedelta
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT/"packaging"/"AXI-1588002.zip"
EXPECTED = "446a6a76cb04ec4e7f098a7d5ad24585184e641fc8ca324ca9ac0ab806569c88"


def no_network(event,args):
    if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
        os._exit(98)


def worker(archive,phase,steps,interval):
    sys.addaudithook(no_network)
    sys.path.insert(0,str(archive))
    from axi import storage,transform,registry,diagnostic,model,audit
    from axi.assets import today
    from axi.__main__ import automatic
    assert str(transform.__file__).startswith(str(archive))
    model.Ollama.generate = lambda *a,**kwargs: os._exit(97)
    spec = json.loads((archive.parent/"fixtures/cart.json").read_bytes())
    def sample(x,k):
        return dict(prices=x,discount=k)

    def oracle(x):
        return min(50000,max(0,sum(x["prices"])-x["discount"]))

    training = [[x,oracle(x)] for x in (sample([12,8],3),sample([1],4),sample([9,5,1],3),sample([50011],3))]
    spec["case"] = training[0][0]
    spec["objective"] = spec["requirements"][0]["text"] = "Synthetic net clipped at 50000"
    if phase==0:
        proposal = transform.induce(spec,training,ceiling=50000)
        key = transform.induce(spec,training,proposal["evidence"],ceiling=50000)["node"]
        ref = key,1,registry.search(key)[0]["sha256"]
        challenge = transform.lesson_challenge(*ref)
        receipt = transform.check_lesson(*ref,challenge,[oracle(x) for x in challenge["cases"]])
        assert receipt["state"]=="validated"
        registry.change(key,1,"promote","synthetic")
    else:
        receipt = json.load(sys.stdin)
        restored = storage.snapshot_check(Path(receipt["path"]),receipt["evidence"],receipt["authority"],restore=True)
        assert restored["status"]=="BOUND"
        assert audit.inspect_store()["status"]=="CLEAN"

    def compute(x,route):
        rid = storage.submit(dict(spec,case=x))
        events = automatic(rid)["events"]
        assert events[-1]["state"]=="COMPLETED"
        info = events[-2]["detail"]
        assert info["route"]==route and info["model_calls"]==0
        payload = Path(".axi/workspaces",rid,"out/result.json").read_bytes()
        assert hashlib.sha256(payload).hexdigest()==events[-1]["detail"]["artifact"]
        assert json.loads(payload)==dict(value=oracle(x))
        return rid

    start = time.monotonic()
    for i in range(steps+1):
        time.sleep(max(0,start+i*interval-time.monotonic()))
        tick = time.monotonic()
        n = phase*(steps+1)+i
        x = sample([49950+n,n%7],n%13)
        rid = compute(x,"L2")
        transform.review_result(rid,dict(value=oracle(x)),(today()+timedelta(days=1)).isoformat())
        compute(x,"L0")
        transform.review_result(rid,withdraw=True)
        compute(x,"L2")
        result = model.offline_check()
        assert result["basic"] and result["model_calls"]==0
        assert len(result["checks"])==5 and all(v["status"]=="PASS" for v in result["checks"].values())
        duration = time.monotonic()-tick
        peak = diagnostic.peak_bytes()
        assert peak is not None and peak>0
        audit_state = audit.inspect_store()["status"] if i%5==0 or i==steps else None
        assert audit_state in (None,"CLEAN")
        print("OFFLINE_CYCLE",json.dumps(dict(phase=phase,index=i,elapsed=round(tick-start,3),
            ms=round(duration*1000,3),peak=peak,ledger=Path(".axi/store.sqlite").stat().st_size,
            audit=audit_state,value=oracle(x),calls=0)),flush=True)
    snap = storage.snapshot_create()
    assert storage.snapshot_check(Path(snap["folder"]),snap["evidence"],snap["authority"])["status"]=="VERIFIED"
    transfer = dict(path=str(Path(snap["folder"]).resolve()),evidence=snap["evidence"],authority=snap["authority"])
    Path("handoff.json").write_text(json.dumps(transfer),encoding="utf8")
    print("OFFLINE_END",json.dumps(dict(phase=phase,bytes=snap["bytes"],files=snap["files"],
            elapsed=round(time.monotonic()-start,3))),flush=True)


def main(long):
    assert hashlib.sha256(BUNDLE.read_bytes()).hexdigest()==EXPECTED
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with zipfile.ZipFile(BUNDLE) as z:
            for name in ("axi.pyz","fixtures/cart.json"):
                z.extract(name,root)
        carry = b""
        for phase in range(2):
            dest = root/("로컬 작업 "+str(phase))
            dest.mkdir()
            cmd = [sys.executable,"-I","-B","-X","utf8",str(Path(__file__).resolve()),
                   str(root/"axi.pyz"),str(phase),"45" if long else "3","60" if long else "0"]
            subprocess.run(cmd,input=carry,cwd=dest,check=True,timeout=3000)
            carry = (dest/"handoff.json").read_bytes()


if __name__=="__main__":
    assert sys.flags.optimize==0
    if len(sys.argv)==5:
        worker(Path(sys.argv[1]),*map(int,sys.argv[2:]))
    else:
        main(sys.argv[1:]==["--long"])

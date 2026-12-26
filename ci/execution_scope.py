"""Compare the read-only assessment with actual same-contract runs on synthetic data."""
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import subprocess
import zipfile

DRIVER=r'''
from pathlib import Path
import sys,json,os
from types import SimpleNamespace
sys.path.insert(0,sys.argv[1])
from axi import transform,registry,storage,node,model
from axi.__main__ import automatic
assert str(transform.__file__).startswith(sys.argv[1])
model.Ollama.generate=lambda *args,**kw:os._exit(97)
def offline(event,args):
    if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
        os._exit(98)
sys.addaudithook(offline)
def load(name):
    return json.loads(Path("fixtures",name+".json").read_bytes())
def run(task,key,kind):
    ref=key,1,registry.search(key)[0]["sha256"]
    file=Path(node.write_package(key,1)["file"])
    def trial(variant,t):
        assessment=registry.assess(*ref,t)
        for mode in (["file","auto"] if kind=="formula" else ["file"]):
            rid=storage.submit(t)
            try:
                trace=(automatic(rid) if mode=="auto" else
                       node.operate(SimpleNamespace(op="run",file=file,run_id=rid)))["events"]
            except PermissionError:
                trace=storage.report(rid)["events"]
                assert trace[-1]["state"]=="HOLD"
            last=trace[-1]
            output=Path(".axi/workspaces",rid,t["output_schema"]["path"])
            route=trace[-2]["detail"].get("route")
            row=dict(kind=kind,variant=variant,mode=mode,status=last["state"],
                    reason=last["detail"].get("reason"),route=route,
                    reported=assessment.get("reason","compatible"),published=output.exists())
            print("MATCH_ROW",json.dumps(row),flush=True)
            if sys.argv[2]=="fixed":
                if variant=="same":
                    assert row["reported"]=="compatible" and row["status"]=="COMPLETED"
                    assert row["published"] and route==("AXNODE" if mode=="file" else "L2")
                else:
                    assert row["reported"]!="compatible" and row["status"]=="HOLD"
                    assert not row["published"] and not route
    trial("same",task)
    trial("output",dict(task,output_schema=dict(path="out/alternative.json",type="object"),
          constraints=dict(task["constraints"],allowed_paths=["out/alternative.json"])))
    trial("environment",dict(task,environment_fingerprint="different"))
task=load("cart")
pairs=[[dict(prices=xs,discount=k),y] for xs,k,y in [([12,8],3,17),([1],4,0),([9,5,1],3,12)]]
task["case"]=pairs[0][0]
proposal=transform.induce(task,pairs)
key=transform.induce(task,pairs,proposal["evidence"])["node"]
ref=key,1,registry.search(key)[0]["sha256"]
transform.check_lesson(*ref,transform.lesson_challenge(*ref),[0,4,0,115])
registry.change(key,1,"promote","synthetic")
run(dict(task,case=dict(prices=[28],discount=3)),key,"formula")
settle=load("settlement")
rid=storage.submit(settle)
assert automatic(rid)["events"][-1]["state"]=="COMPLETED"
key=registry.extract(rid)["node"]
registry.verify(key,1)
registry.change(key,1,"promote","synthetic")
run(settle,key,"settlement")
'''

if __name__=="__main__":
    assert not sys.flags.optimize
    path=Path(__file__).resolve().parents[1]/"packaging/AXI-6ada893.zip"
    assert hashlib.sha256(path.read_bytes()).hexdigest()=="3a57824da83ff460f7bfb22007ce036308b20fa45a8d005dbdef9d5e1eb3296e"
    with TemporaryDirectory() as tmp:
        with zipfile.ZipFile(path) as z:
            z.extractall(tmp)
        subprocess.run([sys.executable,"-I","-B","-X","utf8","-c",DRIVER,
                        str(Path(tmp)/"axi.pyz"),"baseline"],cwd=tmp,check=True,timeout=60)

"""Execution must respect the selected experience scope."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_generation_slot import ROOT, unpack

DRIVER = r'''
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
            steps=trace[-2]["detail"].get("steps",[])
            row=dict(environment=assessment.get("environment"),steps=len(steps),
                    reused=sum(bool(x["reused_run"]) for x in steps),kind=kind,variant=variant,mode=mode,status=last["state"],
                    selection=last["detail"].get("selection"),reason=last["detail"].get("reason"),route=route,
                    reported=assessment.get("reason","compatible"),published=output.exists())
            print("MATCH_ROW",json.dumps(row),flush=True)
            if sys.argv[2]=="fixed":
                if variant=="environment" and kind=="settlement":
                    assert row["reported"]=="compatible" and row["environment"]=="changed"
                    assert row["published"] and row["status"]=="COMPLETED" and route=="AXNODE"
                    assert row["steps"] and not row["reused"]
                elif variant=="same":
                    assert row["reported"]=="compatible" and row["status"]=="COMPLETED"
                    assert row["published"] and route==("AXNODE" if mode=="file" else "L2")
                else:
                    assert row["reported"]!="compatible" and row["status"]=="HOLD"
                    assert not row["published"] and not route
                    if variant=="output" or kind=="settlement":
                        assert row["reported"]==row["reason"]
                        assert row["selection"]==("AXNODE" if mode=="file" else "auto.v1")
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


def exercise(case,archive=None,mode="api"):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if archive:
            target = unpack(case,root,*archive)
        else:
            target = ROOT/"src"
            (root/"fixtures").mkdir()
            for name in ("cart.json","settlement.json"):
                shutil.copyfile(ROOT/"fixtures"/name,root/"fixtures"/name)
        result = subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,str(target),mode],
                                cwd=root,capture_output=True,timeout=55)
        case.assertEqual(result.returncode,0,result.stderr[-1200:])
        print(result.stdout.decode().strip())


class ExecutionScope(unittest.TestCase):
    def test_match_source(self):
        exercise(self,mode="fixed")

    def test_match_package(self):
        exercise(self,("AXI-c2ad53a.zip","8c49dce09eac00e8ca8883f1894513a7f79ea14dc1238b50cada80f13b664b25"),mode="fixed")

"""Candidate compatibility is a read-only observation. No solver or result publication."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_generation_slot import ROOT, unpack

DRIVER = r'''
import json,sys
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from axi import registry,storage,assets,transform,model
from axi.__main__ import automatic
from axi.expression import Program
assert str(registry.__file__).startswith(sys.argv[1])
def load(name):
    return json.loads(Path("fixtures",name+".json").read_bytes())
task=load("cart")
pairs=[[dict(prices=xs,discount=k),y] for xs,k,y in
       [([12,8],3,17),([1],4,0),([9,5,1],3,12)]]
task["case"]=pairs[0][0]
plan=transform.induce(task,pairs)
key=transform.induce(task,pairs,plan["evidence"])["node"]
ref=key,1,registry.search(key)[0]["sha256"]
def state():
    with registry.registry() as db:
        return [db.execute("SELECT * FROM "+name+" ORDER BY rowid").fetchall() for name in
                ("tasks","changes","receipts","active","versions")]
def check(ref,task,reason):
    before=state()
    with patch.object(Program,"run",side_effect=AssertionError("executed")), \
         patch.object(model.Ollama,"generate",side_effect=AssertionError("model")):
        result=registry.assess(*ref,task)
    assert result["execution"]=="NOT_RUN" and result["model_calls"]==0 and before==state()
    if reason in ("L0","L1","L2"):
        assert result["status"]=="COMPATIBLE" and result["auto_route"]==reason and not result["semantic_check"],result
    else:
        assert result["status"]=="HOLD" and result["reason"]==reason,result
    return result
check(ref,task,"not_active")
questions=transform.lesson_challenge(*ref)
transform.check_lesson(*ref,questions,[0,4,0,115])
check(ref,task,"not_active")
registry.change(key,1,"promote","synthetic")
check((key,1,"0"*64),task,"selection_changed")
check(ref,{}, "invalid_spec")
check(ref,dict(task,approved_capabilities=[]),"write_grant_missing")
check(ref,dict(task,environment_fingerprint="changed"),"environment_changed")
check(ref,dict(task,output_schema=dict(path="out/other.json",type="object"),
               constraints=dict(task["constraints"],allowed_paths=["out/other.json"])),"output_changed")
check(ref,dict(task,case=dict(prices=[-1],discount=0)),"outside_example_scope")
check(ref,dict(task,case=dict(amounts=[2],discount=1)),"contract_changed")
check(ref,load("settlement"),"family_changed")
other=dict(task,case=dict(prices=[31],discount=2))
pre=check(ref,other,"L2")
rid=storage.submit(other)
assert automatic(rid)["events"][-2]["detail"]["route"]=="L2"
transform.review_result(rid,dict(value=29),"2099-12-31")
check(ref,other,"L0")
assert automatic(storage.submit(other))["events"][-2]["detail"]["route"]=="L0"
transform.review_result(rid,withdraw=True)
assert check(ref,other,"L2")==pre
settle=load("settlement")
storage_id=storage.submit(settle)
assert automatic(storage_id)["events"][-1]["state"]=="COMPLETED"
node=registry.extract(storage_id)["node"]
registry.verify(node,1)
registry.change(node,1,"promote","synthetic")
otherref=node,1,registry.search(node)[0]["sha256"]
check(otherref,settle,"L1")
meta=assets.register(dict(asset_id="local",source="synthetic:test",observed_at="2000-01-01",
                          review_at="2099-12-31",usage_scope="synthetic",schema=assets.SCHEMA,
                          values={row["vendor"]:1 for row in settle["case"]["rows"]}))
bound=dict(settle,input_refs=[assets.reference(meta,settle["case"]["identity"])])
assert check(otherref,bound,"L1")["dependency"]
assets.withdraw("local",1)
check(otherref,bound,"dependency_unavailable")
p=Path("spec.json")
p.write_text(json.dumps(other),encoding="utf8")
if sys.argv[2]=="window":
    from axi import ui
    root=ui.tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(str(a[1]))
    desk=ui.Desk(root)
    desk.experiences()
    view=desk.manager
    view.reload(ref[2])
    root.update()
    def choose(**kw):
        view.reload(otherref[2])
        return str(p)
    ui.filedialog.askopenfilename=choose
    view.buttons["assess"].invoke()
    assert "선택이 바뀌었습니다" in view.status.get()
    view.reload(ref[2])
    root.update()
    ui.filedialog.askopenfilename=lambda **kw:str(p)
    view.buttons["assess"].invoke()
    assert "조건 일치" in view.status.get() and not errors,errors
    desk.worker.shutdown()
    root.destroy()
registry.change(key,1,"revoke","synthetic")
check(ref,other,"not_active")
Path("ref.json").write_text(json.dumps(ref),encoding="utf8")
print("ASSESS_OK",sys.argv[2],"L2 L0 L2 L1 revoked")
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
        if archive and mode=="api":
            key,v,sha = json.loads((root/"ref.json").read_bytes())
            trial = subprocess.run([sys.executable,"-I",str(target),"experience","assess",key,str(v),
                                    "--sha256",sha,"--spec","spec.json"],cwd=root,capture_output=True,timeout=25)
            case.assertEqual(trial.returncode,3,trial.stderr[-450:])
            case.assertEqual(json.loads(trial.stdout)["reason"],"not_active")


class SpecAssessment(unittest.TestCase):
    def test_readonly_check(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_assessment_window(self):
        exercise(self,mode="window")

    def test_assess_package(self):
        exercise(self,("AXI-0ec1800.zip","db2c146f2e9ad2487a2efe4a4cb5757ffe39ea2328b2a7f34db386e5a45a0a79"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_assess_package_window(self):
        exercise(self,("AXI-0ec1800.zip","db2c146f2e9ad2487a2efe4a4cb5757ffe39ea2328b2a7f34db386e5a45a0a79"),mode="window")

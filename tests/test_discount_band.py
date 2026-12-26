"""An explicit discount range needs separate training, review and activation."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_generation_slot import ROOT, unpack


DRIVER = """
import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from axi import transform,registry,storage
from axi.__main__ import automatic
assert str(transform.__file__).startswith(sys.argv[1])
case=lambda xs,k: dict(prices=xs,discount=k)
band=[100,200,5]
def oracle(x):
    total=sum(x["prices"])
    return max(0,total-x["discount"]-(5 if 100<=total<=200 else 0))
def pairs(xs):
    return [[x,oracle(x)] for x in xs]
train=pairs([case([12,8],3),case([1],4),case([9,5,1],3)])
task=json.loads(Path("fixtures/cart.json").read_bytes())
task["case"]=train[0][0]
Path("spec.json").write_text(json.dumps(task),encoding="utf8")
for value in ([0,10,1],[2,1,1],[1,2,0],[1,2,2],[True,4,1],[1,2,3,4],[1,2**63,5]):
    assert transform.induce(task,train,band=value)["reason"]=="invalid_band"
assert transform.induce(task,train,ceiling=20,band=band)["reason"]=="invalid_band"
assert transform.induce(task,train,band=band)["reason"]=="band_coverage"
train+=pairs([case([90,68],1)])
Path("examples.json").write_text(json.dumps(train),encoding="utf8")
plan=transform.induce(task,train,band=band)
assert plan["status"]=="PROPOSED" and plan["grammar"]=="discount-band.v1",plan
assert transform.induce(task,train,plan["evidence"],band=[101,200,5])["reason"]=="proposal_changed"
if sys.argv[2]=="window":
    from axi import ui
    root=ui.tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(str(a[1]))
    desk=ui.Desk(root)
    lesson=ui.RuleLesson(desk,"spec.json")
    for data,y in train:
        for entry,value in zip(lesson.inputs,[",".join(map(str,data["prices"])),str(data["discount"]),str(y)]):
            entry.set(value)
        lesson.add_button.invoke()
    lesson.band.set("100,200")
    lesson.evaluate()
    assert not lesson.proposal and "차감액" in lesson.feedback.get()
    lesson.band.set("100,200,5")
    lesson.evaluate()
    assert lesson.proposal==plan,lesson.feedback.get()
    def changed(*a,**kw):
        lesson.band.set("101,200,5")
        return True
    ui.messagebox.askyesno=changed
    lesson.save_button.invoke()
    root.update()
    assert not errors and not lesson.proposal and not registry.search(plan["node"]),errors
    desk.worker.shutdown()
    root.destroy()
key=transform.induce(task,train,plan["evidence"],band=band)["node"]
ref=key,1,registry.search(key)[0]["sha256"]
q=transform.review_challenge(*ref)
assert [sum(x["prices"]) for x in q["cases"]]==[99,100,200,201]
try:
    registry.verify(key,1,pairs(q["cases"][1:]))
except ValueError as ex:
    assert "band coverage" in str(ex),ex
else:
    raise AssertionError("range not covered")
result=transform.check_lesson(*ref,q,[oracle(x) for x in q["cases"]],reanswers=[])
assert result["state"]=="validated" and not transform.lookup(task)
registry.change(key,1,"promote","synthetic")
for total in (99,100,103,200,201):
    x=case([1,total-1],2)
    rid=storage.submit(dict(task,case=x))
    trace=automatic(rid)["events"]
    assert trace[-2]["detail"]["route"]=="L2" and not trace[-2]["detail"]["model_calls"]
    assert json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())["value"]==oracle(x)
registry.change(key,1,"revoke","synthetic")
assert not transform.lookup(task)
print("BAND_OK",sys.argv[2],"inclusive range and revocation")
"""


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
            args=[sys.executable,"-I",str(target),"experience","induce","--spec","spec.json",
                  "--examples","examples.json","--band","100","200","5"]
            trial=subprocess.run(args,cwd=root,capture_output=True,timeout=25)
            case.assertEqual(trial.returncode,0,trial.stderr[-500:])
            case.assertEqual(json.loads(trial.stdout)["grammar"],"discount-band.v1")


class BandRule(unittest.TestCase):
    def test_band_source(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_band_window(self):
        exercise(self,mode="window")

    def test_band_package(self):
        exercise(self,("AXI-0cb76c4.zip","d83c00bd5b06e602baea0cd723b038d60e430af134094682327473738d403c71"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_band_package_window(self):
        exercise(self,("AXI-0cb76c4.zip","d83c00bd5b06e602baea0cd723b038d60e430af134094682327473738d403c71"),mode="window")

"""Require distinct above-limit observations before proposing an inferred cap."""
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
oracle=lambda x: min(50000,max(0,sum(x["prices"])-x["discount"]))
task=json.loads(Path("fixtures/cart.json").read_bytes())
def pair(x):
    return [x,oracle(x)]
train=[pair(case(v,k)) for v,k in [([12,8],3),([1],4),([9,5,1],3),([50003],1)]]
task["case"]=train[0][0]
Path("spec.json").write_text(json.dumps(task),encoding="utf8")
def infer(examples,**kwargs):
    return transform.induce(task,examples,infer_ceiling=True,**kwargs)
assert infer(train,ceiling=50000)["reason"]=="conflicting_search"
assert infer(train,band=[2,4,1])["reason"]=="conflicting_search"
assert infer(train[:3])["status"]=="HOLD"
assert infer(train[:3]+[pair(case([50000],0))])["reason"]=="ceiling_coverage"
assert infer(train[:3]+[[case([50001],0),True]])["reason"]=="outside_example_scope"
probe=infer(train)
assert probe["reason"]=="probe_ceiling" and not {"answer","inferred_ceiling","plan"}.intersection(probe)
same=train+[pair(case([50004],2))]
assert infer(same)["reason"]=="probe_ceiling"
limit=train+[pair(case([i,0,0],0)) for i in range(28)]
assert "next_input" not in infer(limit) and infer(limit)["status"]=="HOLD"
assert infer(train+[[probe["next_input"],50002]])["status"]=="HOLD"
full=train+[pair(probe["next_input"])]
guess=infer(full)
assert guess["inferred_ceiling"]==50000 and guess["model_calls"]==0
assert transform.induce(task,full,guess["evidence"],ceiling=50000)["reason"]=="proposal_changed"
assert infer(full+[pair(case([33],2))],approve=guess["evidence"])["reason"]=="proposal_changed"
Path("examples.json").write_text(json.dumps(full),encoding="utf8")
if sys.argv[2]=="window":
    from axi import ui
    root=ui.tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(str(a[1]))
    desk=ui.Desk(root)
    lesson=ui.RuleLesson(desk,"spec.json")
    lesson.infer.set(True)
    for data,y in train:
        for entry,value in zip(lesson.inputs,[",".join(map(str,data["prices"])),str(data["discount"]),str(y)]):
            entry.set(value)
        lesson.add_button.invoke()
    assert not lesson.proposal and not lesson.inputs[2].get()
    assert lesson.inputs[0].get()==str(probe["next_input"]["prices"][0])
    lesson.inputs[2].set("50000")
    lesson.add_button.invoke()
    assert lesson.proposal==guess,lesson.feedback.get()
    def changed(*a,**kw):
        lesson.infer.set(False)
        return True
    ui.messagebox.askyesno=changed
    lesson.save_button.invoke()
    root.update()
    assert not lesson.proposal and not errors and not registry.search(guess["node"])
    desk.worker.shutdown()
    root.destroy()
key=infer(full,approve=guess["evidence"])["node"]
ref=key,1,registry.search(key)[0]["sha256"]
assert registry.search(key)[0]["induction"]["inferred"]
query=transform.review_challenge(*ref)
assert not any(x in query["cases"] for x,y in full)
try:
    registry.verify(key,1,full)
except ValueError:
    pass
else:
    raise AssertionError("training leak")
assert transform.check_lesson(*ref,query,[oracle(x) for x in query["cases"]],reanswers=[])["state"]=="validated"
assert transform.lookup(task) is None
print("GUESS_OK",sys.argv[2],"inferred distinct bound review")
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
                  "--examples","examples.json","--infer-ceiling"]
            trial=subprocess.run(args,cwd=root,capture_output=True,timeout=25)
            case.assertEqual(trial.returncode,0,trial.stderr[-500:])
            case.assertEqual(json.loads(trial.stdout)["inferred_ceiling"],50000)


class InferredCap(unittest.TestCase):
    def test_guess_source(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_guess_window(self):
        exercise(self,mode="window")

    def test_guess_package(self):
        exercise(self,("AXI-c47f5c1.zip","56010ca31e0130dc89adc35f373769f201b7b67a3974b828c226d6d0bb99a327"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_guess_package_window(self):
        exercise(self,("AXI-c47f5c1.zip","56010ca31e0130dc89adc35f373769f201b7b67a3974b828c226d6d0bb99a327"),mode="window")

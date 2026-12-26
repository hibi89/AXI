"""Re-teach a previously rejected rule without changing its history."""
from pathlib import Path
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
def oracle(x):
    return min(50000,max(0,sum(x["prices"])-x["discount"]))
def pairs(xs):
    return [[x,oracle(x)] for x in xs]
train=pairs([case([12,8],3),case([1],4),case([9,5,1],3)])
task=json.loads(Path("fixtures/cart.json").read_bytes())
task["case"]=train[0][0]
task["objective"]=task["requirements"][0]["text"]="Synthetic discount after floor with a 50000 result limit"
old=transform.induce(task,train)
key=transform.induce(task,train,old["evidence"])["node"]
sha=registry.search(key)[0]["sha256"]
challenge=transform.lesson_challenge(key,1,sha)
result=transform.check_lesson(key,1,sha,challenge,[oracle(x) for x in challenge["cases"]],
                              extra=pairs([case([50003],1)])[0])
assert result["state"]=="quarantined"
for bad in (1,0,True,2**63,-9,"9",3.0):
    assert transform.induce(task,train,ceiling=bad)["reason"]=="invalid_ceiling"
assert transform.induce(task,train,ceiling=50000)["reason"]=="ceiling_coverage"
assert transform.induce(task,train+pairs([case([50001],1)]),ceiling=50000)["reason"]=="ceiling_coverage"
train+=pairs([case([50011],3)])
proposal=transform.induce(task,train,ceiling=50000)
assert proposal["status"]=="PROPOSED" and proposal["grammar"]=="capped-sum.v1"
assert transform.induce(task,train,old["evidence"],ceiling=50000)["reason"]=="proposal_changed"
assert len(registry.search(key))==1
if sys.argv[2]=="window":
    from axi import ui
    path=Path("lesson.json")
    path.write_text(json.dumps(task),encoding="utf8")
    root=ui.tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(str(a[1]))
    desk=ui.Desk(root)
    lesson=ui.RuleLesson(desk,path)
    lesson.ceiling.set("50000")
    for x,y in train:
        for field,val in zip(lesson.inputs,[",".join(map(str,x["prices"])),str(x["discount"]),str(y)]):
            field.set(val)
        lesson.add_button.invoke()
    root.update()
    assert lesson.proposal==proposal
    def change(*a,**kw):
        lesson.ceiling.set("50001")
        return True
    ui.messagebox.askyesno=change
    lesson.save_button.invoke()
    assert lesson.proposal is None and len(registry.search(key))==1 and not errors,errors
    lesson.ceiling.set("50000")
    lesson.undo_button.invoke()
    lesson.inputs[2].set("50000")
    lesson.add_button.invoke()
    ui.messagebox.askyesno=lambda *a,**kw: True
    lesson.save_button.invoke()
    root.update()
    assert not errors,errors
    desk.worker.shutdown()
    root.destroy()
else:
    assert transform.induce(task,train,proposal["evidence"],ceiling=50000)["version"]==2
items=registry.search(key)
assert [(r["version"],r["status"]) for r in items]==[(1,"quarantined"),(2,"draft")]
assert items[0]["sha256"]==sha
ref=key,2,items[1]["sha256"]
try:
    registry.verify(key,2,pairs([case([4],1),case([6],2),case([50001],1)]))
except ValueError as exc:
    assert "ceiling coverage" in str(exc)
else:
    raise AssertionError("equality is not crossing")
data=transform.lesson_challenge(*ref)
result=transform.check_lesson(*ref,data,[oracle(x) for x in data["cases"]])
assert result["state"]=="validated"
assert transform.lookup(task) is None
registry.change(key,2,"promote","synthetic")
assert transform.lookup(task)["version"]==2
for amount in (49999,50001,60000):
    x=case([amount],1)
    rid=storage.submit(dict(task,case=x))
    events=automatic(rid)["events"]
    assert events[-1]["state"]=="COMPLETED",events[-1]
    assert events[-2]["detail"]["route"]=="L2" and events[-2]["detail"]["model_calls"]==0
    assert json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())["value"]==oracle(x)
print("CAP_LESSON",sys.argv[2],"quarantined draft validated promoted",49998,50000,50000)
"""


def exercise(case,archive=None,mode="api"):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if archive:
            target = unpack(case,root,*archive)
        else:
            (root/"fixtures").mkdir()
            shutil.copyfile(ROOT/"fixtures/cart.json",root/"fixtures/cart.json")
            target = ROOT/"src"
        result = subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,str(target),mode],
                                cwd=root,capture_output=True,timeout=60)
        case.assertEqual(result.returncode,0,result.stderr[-1300:])
        print(result.stdout.decode().strip())


class CappedLesson(unittest.TestCase):
    def test_cap(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_cap_window(self):
        exercise(self,mode="window")

    def test_zip_ceiling(self):
        exercise(self,("AXI-314404f.zip","81cd3a865ac2d109753982e7dd254170aae4299273c340a5c77472319883e632"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_zip_ceiling_tk(self):
        exercise(self,("AXI-314404f.zip","81cd3a865ac2d109753982e7dd254170aae4299273c340a5c77472319883e632"),mode="window")

    def test_zip_ceiling_cli(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = unpack(self,root,"AXI-314404f.zip","81cd3a865ac2d109753982e7dd254170aae4299273c340a5c77472319883e632")
            spec = json.loads((root/"fixtures/cart.json").read_bytes())
            examples = [[dict(prices=xs,discount=k),y] for xs,k,y in
                        [([12,8],3,17),([1],4,0),([9,5,1],3,12),([50011],3,50000)]]
            spec["case"] = examples[0][0]
            spec["objective"] = spec["requirements"][0]["text"] = "Synthetic net after discount capped at 50000"
            (root/"lesson.json").write_text(json.dumps(spec),encoding="utf8")
            (root/"pairs.json").write_text(json.dumps(examples),encoding="utf8")

            def call(code,*args):
                p = subprocess.run([sys.executable,"-I",str(target),"experience","induce",
                                    "--spec","lesson.json","--examples","pairs.json",*args],
                                   cwd=root,capture_output=True,timeout=20)
                self.assertEqual(p.returncode,code,p.stderr[-600:])
                return json.loads(p.stdout)

            self.assertEqual(call(3)["status"],"HOLD")
            proposal = call(0,"--ceiling","50000")
            self.assertEqual(proposal["status"],"PROPOSED")
            proof = proposal["evidence"]
            self.assertEqual(call(3,"--ceiling","49999","--approve",proof)["status"],"HOLD")
            result = call(0,"--ceiling","50000","--approve",proof)
            self.assertEqual((result["status"],result["version"]),("DRAFT",1))

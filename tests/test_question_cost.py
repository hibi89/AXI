"""Replay the preregistered hybrid against the actual production API on the same inputs."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_generation_slot import ROOT, unpack


DRIVER = """
import runpy,sys,json,hashlib
from pathlib import Path
study = runpy.run_path(sys.argv[1])
sys.addaudithook(study["offline"])
sys.path.insert(0,sys.argv[2])
from axi import transform,model
assert str(transform.__file__).startswith(sys.argv[2])
model.Ollama.generate = lambda *a,**kw: sys.exit(97)
arm = sys.argv[3]
new = sys.argv[4]=="E"
if new and arm=="D":
    sys.path.append(str(Path(sys.argv[1]).parent))
    from question_diversity import varied
    transform.induce = varied(transform,transform.induce)
rows = study["study"](transform,"A" if new else arm)
selected = "A" if new else arm
path = [dict(mode=x["mode"],rule=x["rule"],seed=x["seed"],detail=x[selected]) for x in rows]
if arm == "A":
    pairs = [study["pair"](0,[0]*n,k) for n,k in [(3,1),(4,2),(7,3)]]
    task = study["spec"](0,pairs[0][0])
    def hold(examples):
        probe = transform.induce(task,examples)
        assert probe["status"]=="HOLD" and "plan" not in probe and "evidence" not in probe
        return probe.get("next_input")
    assert hold(pairs)==dict(prices=[2,3],discount=2 if new else 4)
    assert hold([[x,999] for x,_ in pairs]) is None
    assert hold(pairs+[study["pair"](0,[0],i) for i in range(29)]) is None
    assert hold(pairs[1:]+[study["pair"](0,[0],8)]) is None
    key = task["case"]
    task["case"] = dict(units=key["discount"],lots=key["prices"])
    renamed = [[dict(units=x["discount"],lots=x["prices"]),y] for x,y in pairs]
    assert hold(renamed)==dict(lots=[2,3],units=2 if new else 4)
assert not Path(".axi").exists()
print(json.dumps(path,sort_keys=True))
"""


def check(case,archive=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        new = not archive or archive[0] != "AXI-34c727b.zip"
        baseline = (("AXI-34c727b.zip","8e9209ee9e06af9798a5a3a8642c2f8355d28ead07e43593729da1830798ab39")
                    if new else ("AXI-daffce3.zip","2acf86985eb48f37f3d03db63c16941579d4fba3c19ff2a7e4a4879bfce3bf3d"))
        old = unpack(case,root/"reference",*baseline)
        current = unpack(case,root/"candidate",*archive) if archive else ROOT/"src"
        results = []
        for target,method in [(old,"D"),(current,"A")]:
            cwd = root/method
            (cwd/"fixtures").mkdir(parents=True)
            shutil.copyfile(ROOT/"fixtures/cart.json",cwd/"fixtures/cart.json")
            child = subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,
                                    str(ROOT/"ci/label_study.py"),str(target),method,"E" if new else "D"],
                                   cwd=cwd,capture_output=True,timeout=60)
            case.assertEqual(child.returncode,0,child.stderr[-700:])
            results.append(json.loads(child.stdout))
        case.assertEqual(results[0],results[1])
        cases = [row["detail"] for row in results[1]]
        case.assertEqual(len(cases),72)
        case.assertTrue(all(x["outcome"]=="correct" for x in cases))
        case.assertEqual(sum(x["answers"] for x in cases),47 if new else 48)
        import hashlib
        digest = hashlib.sha256(json.dumps(results[1],sort_keys=True).encode()).hexdigest()
        print("QUESTION_REPLAY",json.dumps(dict(archive=bool(archive),cases=72,answers=47 if new else 48,
                                                 correct=72,path_sha256=digest)),flush=True)


class Followup(unittest.TestCase):
    def test_constant_answer_followup(self):
        check(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_constant_answer_tk(self):
        screen(self)


    def test_followup_bundle(self):
        check(self,("AXI-34c727b.zip","8e9209ee9e06af9798a5a3a8642c2f8355d28ead07e43593729da1830798ab39"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_followup_tk_bundle(self):
        screen(self,("AXI-34c727b.zip","8e9209ee9e06af9798a5a3a8642c2f8355d28ead07e43593729da1830798ab39"))


SCREEN = """
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from axi import ui,registry
root=ui.tk.Tk()
errors=[]
root.report_callback_exception=lambda kind,exc,trace:errors.append(kind.__name__)
desk=ui.Desk(root)
task=json.loads(Path("fixtures/cart.json").read_bytes())
task["case"]=dict(prices=[0,0,0],discount=1)
file=Path("zeros.json")
file.write_text(json.dumps(task),encoding="utf8")
lesson=ui.RuleLesson(desk,file)
for n,k in [(3,1),(4,2),(7,3)]:
    for field,val in zip(lesson.inputs,[",".join(["0"]*n),str(k),"0"]):
        field.set(val)
    lesson.add_button.invoke()
root.update()
assert [x.get() for x in lesson.inputs]==["2, 3",sys.argv[2],""]
assert "모두 같습니다" in lesson.feedback.get()
assert lesson.save_button.instate(["disabled"])
lesson.inputs[2].set(str(5-int(sys.argv[2])))
lesson.add_button.invoke()
assert lesson.save_button.instate(["!disabled"]) and not errors
assert lesson.proposal["plan"]["expression"]=="max(0,sum(prices)-discount)"
assert not registry.search("")
desk.worker.shutdown()
root.destroy()
"""


def screen(case,archive=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if archive:
            target = unpack(case,root,*archive)
        else:
            (root/"fixtures").mkdir()
            shutil.copyfile(ROOT/"fixtures/cart.json",root/"fixtures/cart.json")
            target = ROOT/"src"
        child = subprocess.run([sys.executable,"-I","-X","utf8","-c",SCREEN,str(target),
                                "4" if archive and archive[0]=="AXI-34c727b.zip" else "2"],
                               cwd=root,capture_output=True,timeout=40)
        case.assertEqual(child.returncode,0,child.stderr[-650:])

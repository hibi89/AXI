"""Ask again without pre-filling or pinning an earlier answer."""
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
file=Path(result["file"])
original=file.read_bytes()
case5=pairs([case([50003],1)])[0]
def refused(fn):
    try:
        fn()
    except (ValueError,OSError):
        return
    raise AssertionError("accepted")
def draft(n):
    val=transform.induce(task,train,old["evidence"])
    assert val["version"]==n
    return key,n,registry.search(key)[-1]["sha256"]
ref1=key,1,sha
def required():
    with registry.registry() as db:
        return transform.regressions(db,key)
ref2=draft(2)
review=transform.review_challenge(*ref2)
assert review["reask"]==[case5[0]] and not review.get("pinned")
answers=[oracle(x) for x in review["cases"]]
def check(values,data=review):
    return transform.check_lesson(*ref2,data,answers,reanswers=values)
refused(lambda:check(None))
refused(lambda:check([]))
refused(lambda:check([True]))
refused(lambda:check([50000,1]))
refused(lambda:check([50000],dict(review,reask=[case([3],1)])))
file.unlink()
refused(lambda:check([50000]))
file.write_bytes(b"[]")
refused(lambda:check([50000]))
file.write_bytes(original)
assert registry.search(key)[1]["status"]=="draft"
if sys.argv[2]=="window":
    from axi import ui
    root=ui.tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(str(a[1]))
    desk=ui.Desk(root)
    desk.experiences()
    manager=desk.manager
    manager.reload(ref2[2])
    manager.buttons["challenge"].invoke()
    view=manager.challenge
    root.update()
    assert len(view.repeat)==1 and not view.repeat[0].get()
    assert view.repeat[0].winfo_ismapped()
    for field,val in zip(view.fields,answers):
        field.insert(0,str(val))
    view.button.invoke()
    assert "빠짐없이" in view.feedback.get()
    entry=view.repeat[0]
    entry.insert(0,"50000")
    ui.messagebox.askyesno=lambda *a,**kw: False
    view.button.invoke()
    assert registry.search(key)[1]["status"]=="draft"
    def changed(*a,**kw):
        entry.insert("end","2")
        return True
    ui.messagebox.askyesno=changed
    view.button.invoke()
    assert "변경" in view.feedback.get() and registry.search(key)[1]["status"]=="draft"
    entry.delete(5,"end")
    ui.messagebox.askyesno=lambda title,text,**kw:"5건" in text
    ui.messagebox.showinfo=lambda *a,**kw: None
    view.button.invoke()
    root.update()
    assert not errors,errors
    desk.worker.shutdown()
    root.destroy()
else:
    assert check([50000])["state"]=="quarantined"
assert registry.search(key)[1]["status"]=="quarantined" and not required()
ref3=draft(3)
again=transform.review_challenge(*ref3)
assert again["reask"]==[case5[0]]
assert transform.check_lesson(*ref3,again,answers,reanswers=[50002])["state"]=="validated"
assert not required() and transform.lookup(task) is None
train.append(pairs([case([50021],2)])[0])
proposal=transform.induce(task,train,ceiling=50000)
assert transform.induce(task,train,proposal["evidence"],ceiling=50000)["version"]==4
ref4=key,4,registry.search(key)[-1]["sha256"]
updated=transform.review_challenge(*ref4)
assert updated["reask"]==[case5[0]]
result=transform.check_lesson(*ref4,updated,[oracle(x) for x in updated["cases"]],reanswers=[50000])
assert result["state"]=="validated" and not required() and transform.lookup(task) is None
train.pop()
ref5=draft(5)
pending=transform.review_challenge(*ref5)
preview=transform.pin_rejected(*ref1)
transform.pin_rejected(*ref1,approve=preview["evidence"])
refused(lambda:transform.check_lesson(*ref5,pending,answers,reanswers=[50000]))
confirmed=transform.review_challenge(*ref5)
assert confirmed["reask"]==[] and confirmed["pinned"]==[case5]
print("AGAIN_OK",sys.argv[2],"missing changed reasked corrected stale pinned")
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

class AskAgain(unittest.TestCase):
    def test_again_source(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_again_window(self):
        exercise(self,mode="window")

    def test_again_package(self):
        exercise(self,("AXI-e3be818.zip","bcbd0b83d50fd2a125cc82817efe40d0e187b6d35bee24e2f96dfd0052d1d390"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_again_package_window(self):
        exercise(self,("AXI-e3be818.zip","bcbd0b83d50fd2a125cc82817efe40d0e187b6d35bee24e2f96dfd0052d1d390"),mode="window")

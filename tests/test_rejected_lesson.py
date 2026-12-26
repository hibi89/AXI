"""Carry a reviewed initial failure across later drafts and promotions."""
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
preview=transform.pin_rejected(*ref1)
assert not required() and preview["pairs"]==[case5]
ref2=draft(2)
refused(lambda: transform.pin_rejected(*ref1,approve=preview["evidence"]))
questions=transform.lesson_challenge(*ref2)
answers=[oracle(x) for x in questions["cases"]]
assert transform.check_lesson(*ref2,questions,answers)["state"]=="validated"
if sys.argv[2]=="cli":
    import subprocess
    def cli(*args):
        p=subprocess.run([sys.executable,"-I",sys.argv[1],"experience","pin-rejected",key,"1",
                          "--sha256",sha,*args],timeout=15,capture_output=True)
        assert not p.returncode,p.stderr[-380:]
        return json.loads(p.stdout)
    registry.change(key,2,"promote","synthetic")
    refused(lambda: transform.pin_rejected(*ref1))

ref3=draft(3)
before=transform.lesson_challenge(*ref3)
if sys.argv[2]=="cli":
    other=draft(4)
    assert transform.check_lesson(*other,transform.lesson_challenge(*other),answers)["state"]=="validated"
    registry.change(key,4,"promote","synthetic")
    registry.change(key,4,"revoke","synthetic")
    assert registry.search(key)[1]["status"]=="retired"
preview=transform.pin_rejected(*ref1)
file.write_bytes(b"[]")
refused(lambda: transform.pin_rejected(*ref1,approve=preview["evidence"]))
file.write_bytes(original)
assert not required()
if sys.argv[2]=="window":
    from axi import ui
    root=ui.tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(str(a[1]))
    desk=ui.Desk(root)
    desk.experiences()
    manager=desk.manager
    manager.reload(sha)
    manager.buttons["pin"].invoke()
    root.update()
    manager.pin_window.win.destroy()
    assert not required()
    manager.buttons["pin"].invoke()
    manager.reload(ref3[2])
    manager.pin_window.button.invoke()
    assert not required()
    manager.reload(sha)
    manager.buttons["pin"].invoke()
    manager.pin_window.button.invoke()
    root.update()
    assert not errors and len(required())==1,(errors,manager.status.get())
elif sys.argv[2]=="cli":
    receipt=cli()
    assert receipt==preview
    assert cli("--approve",receipt["evidence"])==dict(status="PINNED",count=1)
else:
    assert transform.pin_rejected(*ref1,approve=preview["evidence"])["count"]==1
assert len(required())==1
refused(lambda: transform.pin_rejected(*ref1))
if sys.argv[2]=="cli":
    refused(lambda: registry.change(key,2,"rollback","synthetic"))
else:
    refused(lambda: registry.change(key,2,"promote","synthetic"))
refused(lambda: transform.check_lesson(*ref3,before,answers))
refused(lambda: registry.verify(key,3,pairs(before["cases"])))
refused(lambda: registry.verify(key,3,pairs(before["cases"])+[[case5[0],50002]]))
data=transform.lesson_challenge(*ref3)
assert data["pinned"]==[case5]
file.write_bytes(b"[]")
refused(lambda: transform.check_lesson(*ref3,data,answers))
file.write_bytes(original)
if sys.argv[2]=="window":
    manager.reload(ref3[2])
    manager.buttons["challenge"].invoke()
    view=manager.challenge
    assert "고정 반례 1건" in view.feedback.get()
    for field,val in zip(view.fields,answers):
        field.insert(0,str(val))
    ui.messagebox.askyesno=lambda title,text,**kw: "5건" in text
    ui.messagebox.showinfo=lambda *a,**kw: None
    view.button.invoke()
    root.update()
    assert not errors,errors
    desk.worker.shutdown()
    root.destroy()
else:
    retry=transform.check_lesson(*ref3,data,answers)
    assert retry["n"]==5 and retry["errors"]==[[4,"mismatch"]]
assert registry.search(key)[2]["status"]=="quarantined"
assert transform.lookup(task) is None
final=5 if sys.argv[2]=="cli" else 4
train.append(pairs([case([50021],2)])[0])
proposal=transform.induce(task,train,ceiling=50000)
assert transform.induce(task,train,proposal["evidence"],ceiling=50000)["version"]==final
ref4=key,final,registry.search(key)[-1]["sha256"]
data=transform.lesson_challenge(*ref4)
assert data["pinned"]==[case5]
passed=transform.check_lesson(*ref4,data,[oracle(x) for x in data["cases"]])
assert passed["state"]=="validated" and passed["n"]==5
assert json.loads(Path(passed["file"]).read_bytes())[-1]==case5
registry.change(key,final,"promote","synthetic")
assert transform.lookup(task)["version"]==final
refused(lambda: transform.pin_rejected(*ref3))
x=case([50012],2)
rid=storage.submit(dict(task,case=x))
events=automatic(rid)["events"]
assert events[-2]["detail"]["route"]=="L2" and events[-2]["detail"]["model_calls"]==0
assert json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())["value"]==50000
print("PIN_REPLAY",sys.argv[2],"v2-blocked v3-quarantined",f"v{final}-promoted",50000)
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


class PinnedCase(unittest.TestCase):
    def test_pin_rejected(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_pin_rejected_window(self):
        exercise(self,mode="window")

    def test_zip_pin(self):
        exercise(self,("AXI-1588002.zip","446a6a76cb04ec4e7f098a7d5ad24585184e641fc8ca324ca9ac0ab806569c88"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_zip_pin_tk(self):
        exercise(self,("AXI-1588002.zip","446a6a76cb04ec4e7f098a7d5ad24585184e641fc8ca324ca9ac0ab806569c88"),mode="window")

    def test_zip_pin_cli(self):
        exercise(self,("AXI-1588002.zip","446a6a76cb04ec4e7f098a7d5ad24585184e641fc8ca324ca9ac0ab806569c88"),mode="cli")

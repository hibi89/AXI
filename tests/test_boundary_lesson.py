"""Exercise the optional fifth answer in an isolated workspace, including actual Tk callbacks."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_generation_slot import ROOT, unpack

DRIVER = """
import sys, json
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,sys.argv[1])
from axi import registry, transform
assert str(transform.__file__).startswith(sys.argv[1])
task=json.loads(Path("fixtures/cart.json").read_bytes())
case=lambda xs,n: dict(prices=xs,discount=n)
train=[[case([12,8],3),17],[case([1],4),0],[case([9,5,1],3),12]]
task["case"]=train[0][0]
proposal=transform.induce(task,train)
node=transform.induce(task,train,proposal["evidence"])["node"]
item=registry.search(node)[0]
ref=node,1,item["sha256"]
data=transform.lesson_challenge(*ref)
answers=[max(0,sum(x["prices"])-x["discount"]) for x in data["cases"]]
edge=case([50003],1)
def untouched():
    assert not list(Path(".axi/checks").glob("*.json"))
    assert transform.lesson_challenge(*ref)==data
mode=sys.argv[2]
if mode=="window":
    from axi import ui
    root=ui.tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *args: errors.append(str(args[1]))
    receipts=[]
    view=ui.LessonCheck(SimpleNamespace(win=root,item=item,reload=receipts.append,status=ui.tk.StringVar(root)))
    root.update()
    for field,n in zip(view.fields,answers):
        field.insert(0,str(n))
    first,second,last=view.boundary
    first.insert(0,"50003")
    ui.messagebox.askyesno=lambda *a,**kw: errors.append("premature")
    view.button.invoke()
    untouched()
    second.insert(0,"1")
    last.insert(0,"50000")
    ui.messagebox.askyesno=lambda *a,**kw: False
    view.button.invoke()
    untouched()
    def changed(*a,**kw):
        last.insert("end","0")
        return True
    ui.messagebox.askyesno=changed
    view.button.invoke()
    untouched()
    last.delete(5,"end")
    ui.messagebox.askyesno=lambda title,message,**kw: "5건" in message and kw["default"]=="no"
    ui.messagebox.showinfo=lambda *a,**kw: None
    view.button.invoke()
    assert not errors and receipts==[ref[2]], (errors,receipts)
    root.destroy()
else:
    for bad in ([edge,True],[edge,2**96],train[1],[data["cases"][0],0],
                [case([-1],1),0],[case([True],1),1],[edge],[],False):
        try:
            transform.check_lesson(*ref,data,answers,extra=bad)
        except ValueError:
            untouched()
        else:
            raise AssertionError(bad)
    extra=None if mode=="basic" else [edge,50002 if mode=="valid" else 50000]
    result=transform.check_lesson(*ref,data,answers,extra=extra)
    assert result["n"]==(4 if extra is None else 5)
    assert result["state"]==("quarantined" if mode=="wrong" else "validated")
stored,=Path(".axi/checks").glob("*.json")
pairs=json.loads(stored.read_bytes())
assert pairs[:4]==[[x,y] for x,y in zip(data["cases"],answers)]
assert pairs[4:]==([] if mode=="basic" else [[edge,50002 if mode=="valid" else 50000]])
assert registry.search(node)[0]["status"]==("quarantined" if mode in {"window","wrong"} else "validated")
print("LESSON_EDGE",mode,len(pairs),registry.search(node)[0]["status"])
"""


def exercise(case,archive=None,window=False):
    for mode in (["window"] if window else ["basic","valid","wrong"]):
        with tempfile.TemporaryDirectory() as tmp:
            from pathlib import Path
            root = Path(tmp)
            if archive:
                target = unpack(case,root,*archive)
            else:
                (root/"fixtures").mkdir()
                shutil.copyfile(ROOT/"fixtures/cart.json",root/"fixtures/cart.json")
                target = ROOT/"src"
            result = subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,str(target),mode],
                                    cwd=root,capture_output=True,timeout=40)
            case.assertEqual(result.returncode,0,result.stderr[-900:])
            print(result.stdout.decode().strip())


class BoundaryLesson(unittest.TestCase):
    def test_optional_example(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_optional_window(self):
        exercise(self,window=True)

    def test_archive_extra(self):
        exercise(self,("AXI-2529018.zip","efb3c1fae9ecffe99808e675782e548c8f65b8c38b21f2cc30bce8b9fa7e913d"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_archive_window(self):
        exercise(self,("AXI-2529018.zip","efb3c1fae9ecffe99808e675782e548c8f65b8c38b21f2cc30bce8b9fa7e913d"),window=True)

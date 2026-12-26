"""Optional v3 review never executes the submitted example."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from test_generation_slot import ROOT, unpack

DRIVER=r'''
from pathlib import Path
import json,sys
sys.path.insert(0,sys.argv[1])
from axi import domains,transfer
from axi.__main__ import automatic
assert str(domains.__file__).startswith(sys.argv[1])
source="""raise RuntimeError("unexecuted marker")
def demo(a=[]):
    try:
        assert (True, "message")
        x = {1: 0, True: 1}
        if a is 3:
            return a
            print(a)
    except:
        pass
    finally:
        return 1
"""
v2=domains.review(dict(source=source),extended=True)
v3=domains.review(dict(source=source),extended=True,flow=True)
assert v2["rules"]==v3["rules"][:5] and len(v2["findings"])==5,v2
assert all(x in v3["findings"] for x in v2["findings"]) and not v3["executed"]
assert [(x["line"],x["rule"]) for x in v3["findings"] if x["rule"] not in v2["rules"]]==[
    (2,"unreachable-next"),(8,"unreachable-next"),(12,"finally-exit")],v3
p=Path("예시.py")
p.write_text(source,encoding="utf-8-sig")
if sys.argv[2]=="window":
    from axi import ui
    root=ui.tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(str(a[1]))
    desk=ui.Desk(root)
    menu=root.nametowidget(root.cget("menu"))
    ui.filedialog.askopenfilename=lambda **kw:str(p)
    queued=[]
    desk.refresh=queued.append
    for accept in (False,True):
        ui.messagebox.askyesno=lambda *a,**kw: accept
        menu.invoke("Python 흐름 검토")
        assert len(queued)==int(accept) and not errors,errors
    rid=queued[0]
    desk.worker.shutdown()
    root.destroy()
else:
    rid=domains.submit_review(p,flow=True)
events=automatic(rid)["events"]
assert events[-1]["state"]=="COMPLETED" and events[-2]["detail"]["model_calls"]==0
data=json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())
assert data==v3
report=transfer.export_table(rid)
html=Path(report["file"]).read_text(encoding="utf8")
assert "7개 규칙" in html and "finally-exit" in html and "unexecuted marker" not in html
print("FLOW_OK",sys.argv[2],"v3 seven rules")
'''


def exercise(case,archive=None,mode="api"):
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        target=unpack(case,root,*archive) if archive else ROOT/"src"
        trial=subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,str(target),mode],
                             cwd=root,capture_output=True,timeout=30)
        case.assertEqual(trial.returncode,0,trial.stderr[-1200:])
        print(trial.stdout.decode().strip())
        if archive and mode=="api":
            def cli(*args):
                raw=subprocess.check_output([sys.executable,"-I",str(target),*args],cwd=root,timeout=20)
                return json.loads(raw)
            rid=cli("review-python","예시.py","--synthetic","--flow")["run_id"]
            case.assertEqual(cli("run",rid)["events"][-1]["state"],"COMPLETED")
            case.assertEqual(cli("export-table","--run",rid)["rows"],8)


class ReviewFlow(unittest.TestCase):
    def test_flow_source(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_flow_window(self):
        exercise(self,mode="window")

    def test_flow_package(self):
        exercise(self,("AXI-1106d49.zip","7be7623712c53e1e86ccec5029f1cc9ffbdb556f3924a67f9b3dd38dbab64e14"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_flow_package_window(self):
        exercise(self,("AXI-1106d49.zip","7be7623712c53e1e86ccec5029f1cc9ffbdb556f3924a67f9b3dd38dbab64e14"),mode="window")

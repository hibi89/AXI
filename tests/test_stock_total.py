"""Explicit row identity and matching units are required before inventory arithmetic."""
import json
import sys
from pathlib import Path
import tempfile
import unittest
import subprocess
from test_generation_slot import ROOT,unpack

DRIVER=r'''
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from axi.model import offline_ask
assert str(sys.modules["axi.model"].__file__).startswith(sys.argv[1])
def deny(event,args):
    if event.startswith("socket."):
        raise AssertionError(event)
sys.addaudithook(deny)
def write(name,data):
    p=Path(name)
    p.write_bytes(data.encode("utf-8-sig"))
    return p
head="번호,품목,단위,수량\n"
a=write("a.csv",head+"01,건전지,개,9\n1,건전지,개,2\n3,양초,상자,1")
b=write("b.tsv","품목\t수량\t단위\t번호\n건전지\t9\t개\t01\n건전지\t2\t개\t2")
q="품목=건전지 -> 수량"
def ask(files=(a,b),query=q,receipt=None,key="번호",unit="단위"):
    r=offline_ask(query,files,"forbidden",recheck=receipt,total_by=key,unit_column=unit)
    assert r["model_calls"]==0
    return r
def held(reason,*args,**kwargs):
    r=ask(*args,**kwargs)
    assert r["reason"]==reason and r["status"]=="HOLD" and "total" not in r,r
row=ask()
assert (row["total"],row["unique"],row["duplicates"],row["unit"])==(13,3,1,"개")
assert row["excerpts"][2]["document"]==2
if sys.argv[2]=="window":
    from concurrent.futures import ThreadPoolExecutor
    from types import SimpleNamespace
    from axi import ui
    import time
    root=ui.tk.Tk()
    with ThreadPoolExecutor(1) as pool:
        view=ui.OfflineQuestions(SimpleNamespace(window=root,worker=pool))
        view.attach([a,b])
        view.question.insert("1.0",q)
        view.key_col.insert(0,"번호")
        view.unit_col.insert(0,"단위")
        for button,phrase in ((view.ask,"중복 제외 1개"),(view.recheck,"내용 일치")):
            button.invoke()
            end=time.monotonic()+5
            while time.monotonic()<end and phrase not in view.out.get("1.0","end"):
                root.update()
                time.sleep(.01)
            out=view.out.get("1.0","end")
            assert phrase in out and "13 개" in out,out
        view.clear.invoke()
        assert not view.key_col.get() and not view.unit_col.get()
    root.destroy()
else:
    pin=row["input_receipt"]
    assert ask(receipt=pin)["rechecked"]
    held("inputs_changed",receipt=pin,key="품목")
    held("inputs_changed",receipt=pin,query=q+" ")
    held("inputs_changed",receipt=pin,key=None,unit=None)
    held("stock_columns",key=None)
    held("stock_columns",key="수량")
    held("stock_columns",[a,write("extra.csv","번호,품목,단위,수량,x\n1,건전지,개,2,a")])
    for tail,reason in (("01,건전지,개,4","stock_changed"),("1,다름,개,2","stock_changed"),
                        ("4,건전지,상자,3","stock_unit"),(",양초,개,1","stock_identity"),
                        ("4,건전지,,4","stock_unit")):
        held(reason,[a,b,write("last.csv",head+tail)])
    for qty in ("-1","1.2","01","1e2","１２","", "1234567890123","=2+2"):
        held("stock_quantity",[write("qty.csv",head+"4,건전지,개,"+qty)])
    assert ask([write("z.csv",head+"4,건전지,개,0")])["total"]==0
    held("key_not_found",query="품목=물 -> 수량")
    held("mixed_sources",[a,write("txt.md","ignored")])
    for n in range(1,9):
        paths=[write(str(i)+".csv",head+"".join(f"{k},건전지,개,{k%19}\n" for k in range(i*40,i*40+50)))
               for i in range(n)]
        out=ask(paths)
        assert out["total"]==sum(k%19 for k in range(n*40+10))
        assert out["unique"]==n*40+10 and out["duplicates"]==10*(n-1)
        assert len(out["excerpts"])==5
    held("stock_limit",[write("large.csv",head+"".join(f"{k},X,u,1\n" for k in range(20001)))])
print("STOCK_OK",sys.argv[2])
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
            row=cli("ask","--text","a.csv","--text","b.tsv","--question","품목=건전지 -> 수량",
                    "--total-by","번호","--unit-column","단위")
            case.assertEqual(row["total"],13)


class StockTotal(unittest.TestCase):
    def test_stock_source(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_stock_window(self):
        exercise(self,mode="window")

    def test_stock_package(self):
        exercise(self,("AXI-54c28bc.zip","952b28e194ba46aeeaf9f22c6b2964b9904ce8d3dd818f763e2218134e14d34a"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_stock_package_window(self):
        exercise(self,("AXI-54c28bc.zip","952b28e194ba46aeeaf9f22c6b2964b9904ce8d3dd818f763e2218134e14d34a"),mode="window")

"""A structured lookup must not send table data to a model."""
import json
from pathlib import Path
import subprocess
import tempfile
import sys
import unittest
from test_generation_slot import ROOT, unpack

DRIVER = r'''
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from axi.model import offline_ask
assert "axi.model" in sys.modules and str(sys.modules["axi.model"].__file__).startswith(sys.argv[1])
def deny(event,args):
    if event.startswith("socket."):
        raise AssertionError(event)
sys.addaudithook(deny)
def write(path, data):
    p = Path(path)
    p.write_bytes(data.encode("utf-8-sig"))
    return p
header="코드,품목,창고,수량\r\n"
body='01,"랜턴, 소형",서쪽,2\r\n1,손전등,동쪽,9\r\n01,손전등,동쪽,3\r\n'
a=write("비상.CSV",header+body)
q="코드=01 & 창고=동쪽 -> 수량"
def ask(files=(a,),query=q,receipt=None):
    r=offline_ask(query,files,"unused",recheck=receipt)
    assert r["model_calls"]==0
    return r
def held(reason,*args):
    r=ask(*args)
    assert r.get("reason")==reason and r["status"]=="HOLD" and "answer" not in r,r
r=ask()
assert r["answer"]=="3" and r["excerpts"][0]["line"]==4 and r["excerpts"][0]["text"]=="01,손전등,동쪽,3"
if sys.argv[2]=="window":
    import tkinter as tk, time
    from types import SimpleNamespace
    from concurrent.futures import ThreadPoolExecutor
    from unittest.mock import patch
    from axi.ui import OfflineQuestions
    root=tk.Tk()
    with ThreadPoolExecutor(1) as worker, patch("axi.ui.messagebox.askyesno",side_effect=AssertionError):
        view=OfflineQuestions(SimpleNamespace(window=root,worker=worker))
        view.attach([a])
        assert "표 조회" in view.out.get("1.0","end")
        view.model.insert(0,"unused")
        view.question.insert("1.0",q)
        for button,need in ((view.ask,"4행"),(view.recheck,"내용 일치")):
            button.invoke()
            end=time.monotonic()+5
            while time.monotonic()<end and need not in view.out.get("1.0","end"):
                root.update()
                time.sleep(.01)
            out=view.out.get("1.0","end")
            assert need in out and "열 이름" in out and "01,손전등,동쪽,3" in out,out
    root.destroy()
else:
    receipt=r["input_receipt"]
    assert ask([a],"품목=랜턴, 소형 -> 수량")["answer"]=="2"
    assert ask([a],"코드=1 -> 수량")["answer"]=="9"
    assert ask([write("new.csv",header+body)],q,receipt)["rechecked"]
    held("inputs_changed",[write("new.tsv",header+body)],q,receipt)
    held("inputs_changed",[a],q+" ",receipt)
    held("inputs_changed",[write("new.csv",header+body+"01,A,B,C\n")],q,receipt)
    held("documents_unavailable",["missing.csv"],q,receipt)
    held("mixed_sources",[a,write("read.md","품목=3")])
    held("table_columns",[a,write("foreign.csv","code,name\n1,2")])
    held("key_not_found",[a],"코드=001 -> 수량")
    for bad in ("질문","a=a & a=b -> 수량","= -> 수량","x=1 -> a -> b","x=1 ->",q+"\n"):
        held("table_query",[a],bad)
    for bad in ("", "코드,수량,수량\n1,1,1",header+body+"a,b\n",header+body+"a,b,c,"+"8"*481,
                header+body+'a,"b\nc",d,3',header+body+"\n",header+body+"\x00",header+body+"\u2028"):
        held("table_format",[a,write("bad.csv",bad)])
    held("invalid_record",[a,write("bad.csv",header+"01,a,동쪽,")])
    b=write("next.tsv","창고\t수량\t코드\n"+"동쪽\t3\t01\n"*12)
    assert ask([a,b])["matches"]==13
    write("next.tsv",b.read_text(encoding="utf-8-sig")+"".join(f"동쪽\t{i}\t01\n" for i in range(4,10)))
    x=ask([a,b])
    assert x["reason"]=="conflicting_values" and x["matches"]==19 and x["more_values"] and len(x["excerpts"])==5
    assert x["excerpts"][1]["line"]==14 and x["excerpts"][1]["document"]==2
print("TABLE_OK",sys.argv[2])
'''


def exercise(case,archive=None,mode="api"):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        target=unpack(case,root,*archive) if archive else ROOT/"src"
        result=subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,str(target),mode],
                              cwd=root,capture_output=True,timeout=35)
        case.assertEqual(result.returncode,0,result.stderr[-1200:])
        print(result.stdout.decode().strip())
        if archive and mode=="api":
            for extra,code in (([],0),(["--text","next.tsv"],3)):
                trial=subprocess.run([sys.executable,"-I",str(target),"ask","--text","비상.CSV",
                                      "--question","코드=01 & 창고=동쪽 -> 수량",*extra],
                                     cwd=root,capture_output=True,timeout=25)
                case.assertEqual(trial.returncode,code,trial.stderr[-480:])
                row=json.loads(trial.stdout)
                case.assertEqual(row.get("reason") if code else row.get("answer"),
                                 "conflicting_values" if code else "3")


class LocalTable(unittest.TestCase):
    def test_table_source(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_table_window(self):
        exercise(self,mode="window")

    def test_table_package(self):
        exercise(self,("AXI-9814b37.zip","17e57420a6b9f26361b6165175fe0035a40aa677582e94d5b9cc56e439772f87"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_table_package_window(self):
        exercise(self,("AXI-9814b37.zip","17e57420a6b9f26361b6165175fe0035a40aa677582e94d5b9cc56e439772f87"),mode="window")

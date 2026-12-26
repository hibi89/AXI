"""Compare two dialogue budgets without loading any model."""
import sys
from pathlib import Path
import subprocess
import tempfile
import json
import unittest
from test_generation_slot import ROOT,unpack

DRIVER=r'''
import json,sys,time
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from axi import model
assert str(model.__file__).startswith(sys.argv[1])
record=[]
mode="ok"
weight={"name":"demo:latest","digest":"a"*64}
model.local_model=lambda *args: dict(weight)
class Stub:
    def __init__(self,host,port,timeout):
        assert host=="127.0.0.1" and port==11434
    def request(self,method,path,raw,headers):
        assert method=="POST" and path=="/api/generate"
        data=json.loads(raw)
        p=data["prompt"]
        msg=json.loads(p.split("\n")[-1])
        record.append(dict(size=len(p.encode()),ctx=data["options"].get("num_ctx"),
                           answer=data["options"]["num_predict"],prior=len(msg["history"])//2))
        assert len(msg["history"])%2==0 and msg["question"]==question
    def getresponse(self):
        return self
    status=200
    def read(self,n):
        if mode=="change":
            weight["digest"]="b"*64
        return json.dumps(dict(done=True,model=weight["name"],response=json.dumps({"answer":"표본"*80}),
              done_reason="length" if mode=="limited" else "stop",
              prompt_eval_count=2040 if mode=="large" else 160,
              eval_count=257 if mode=="long" else 50)).encode()
    def close(self):
        pass
model.http.client.HTTPConnection=Stub
if sys.argv[2]=="window":
    from axi import ui
    from concurrent.futures import ThreadPoolExecutor
    from types import SimpleNamespace
    root=ui.tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(str(a[1]))
    question="문맥 확인"
    with ThreadPoolExecutor(1) as pool:
        view=ui.LocalChat(SimpleNamespace(window=root,worker=pool))
        view.model.insert(0,"demo")
        view.short_option.invoke()
        view.question.insert("1.0",question)
        ui.messagebox.askyesno=lambda *a,**kw:False
        view.send_button.invoke()
        assert not record and not view.chat
        def changed(*args,**kw):
            view.short.set(False)
            return True
        ui.messagebox.askyesno=changed
        view.send_button.invoke()
        assert not record and not view.chat
        view.short.set(True)
        ui.messagebox.askyesno=lambda *a,**kw:True
        view.send_button.invoke()
        end=time.monotonic()+5
        while view.pending and time.monotonic()<end:
            root.update()
            time.sleep(.01)
        assert not errors and record[-1]["ctx"]==2048 and view.short_option.instate(["disabled"])
        assert "표본" in view.out.get("1.0","end")
        view.clear()
        assert view.short_option.instate(["!disabled"])
    root.destroy()
else:
    results=[]
    for short in (False,True):
        record.clear()
        chat=model.Conversation("demo",short_context=short)
        for i in range(12):
            question=["한글 문맥","ABC","🧭"] [i%3]*20+str(i)
            r=chat.send(question)
            assert r["status"]=="MODEL_DRAFT",r
            last=record[-1]
            assert last["ctx"]==(2048 if short else None) and last["answer"]==256
            assert last["size"]<=(1536 if short else 12288)
            assert r["prior_pairs"]==last["prior"] and r["omitted"]==i-last["prior"]
            results.append(dict(short=short,index=i,omitted=r["omitted"],**last))
        if not short:
            continue
        question="한"*900
        assert chat.send(question)["reason"]=="short_limit" and len(record)==12
        question="질문"
        for mode,why in (("large","context_exceeded"),("long","context_exceeded"),
                         ("limited","generation_limit"),("change","model_changed")):
            assert chat.send(question)["reason"]==why
        mode="ok"
        chat.clear()
        assert not chat.send(question)["prior_pairs"]
    print("SHORT_DATA",json.dumps(results))
print("SHORT_OK",sys.argv[2])
'''


def exercise(case,archive=None,mode="api"):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        target=unpack(case,root,*archive) if archive else ROOT/"src"
        trial=subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,str(target),mode],
                             cwd=root,capture_output=True,timeout=35)
        case.assertEqual(trial.returncode,0,trial.stderr[-900:])
        print(trial.stdout.decode().strip())
        if archive and mode=="api":
            trial=subprocess.run([sys.executable,"-I","-X","utf8",str(target),"chat","--model","demo",
                                  "--short-context"],cwd=root,input=("한"*900+"\n/clear\n/exit\n").encode(),
                                  capture_output=True,timeout=20)
            rows=[json.loads(x) for x in trial.stdout.splitlines()]
            case.assertEqual([x.get("reason",x["status"]) for x in rows],["short_limit","CLEARED"])


class ChatBudget(unittest.TestCase):
    def test_short_source(self):
        exercise(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_short_window(self):
        exercise(self,mode="window")

    def test_short_package(self):
        exercise(self,("AXI-2a03b84.zip","ddc3b06c7c11ed82ed97d330251916e76271b69cfcb8712b426dbb861a80010a"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_short_package_window(self):
        exercise(self,("AXI-2a03b84.zip","ddc3b06c7c11ed82ed97d330251916e76271b69cfcb8712b426dbb861a80010a"),mode="window")

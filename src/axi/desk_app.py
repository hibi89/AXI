"""Launch the native desk or run the self check in an isolated sample workspace."""
import json
from pathlib import Path
import sys
import tempfile
import time
from .desk_store import Workspace
from .desk_ui import Desk,SAMPLES,TYPES,val,put,tk,messagebox

def check(root):
    from .desk_engine import EDITION
    with tempfile.TemporaryDirectory() as tmp:
        store=Workspace(Path(tmp)/"한글 시험 & 업무")
        ui=Desk(root,store)
        root.update()
        # First-run UI checks never use the user's workspace or the network.
        faults=[]
        def error(*args):faults.append(str(args)[:240])
        root.report_callback_exception=error
        messagebox.showerror=error
        messagebox.askyesno=lambda *args,**kwargs:True
        ui.new()
        tested={}
        for kind in ('auto','work','settle','repair','edit'):
            ui.mode.current(TYPES.index(kind))
            ui.switch()
            ui.sample()
            root.update()
            if not ui.submit.winfo_ismapped():raise RuntimeError("submit hidden")
            ui.submit.invoke()
            until=time.monotonic()+20
            while ui.busy and time.monotonic()<until:
                root.update()
                time.sleep(.02)
            if faults or ui.busy or not ui.selected:raise RuntimeError(str(faults))
            i=ui.selected
            r=store.result(i)
            tested[kind]=r["status"]
            if r["status"]!="SOLVED":raise RuntimeError(kind+"/"+r["summary"])
            if kind in ("repair","edit"):
                ui.apply.invoke()
                if store.get(i)["status"]!="APPLIED":raise RuntimeError("write")
                ui.undo.invoke()
                if store.get(i)["status"]!="RESTORED":raise RuntimeError("restore")
            if kind=="settle":
                ui.save.invoke()
                ui.take.invoke()
                if "250" not in val(ui.data):raise RuntimeError("broken handoff")
            if kind=="repair":layout=[root.winfo_width(),root.winfo_height(),ui.submit.winfo_rooty()-root.winfo_rooty()+ui.submit.winfo_height()]
        if not ui.models:raise RuntimeError("missing experience")
        ui.new()
        ui.memory.current(1)
        ui.reuse()
        put(ui.data,SAMPLES["settle"][1].replace("50","75"))
        ui.add.invoke()
        if len(store.queue())!=1:raise RuntimeError("queue")
        ui.resume.invoke()
        until=time.monotonic()+20
        while ui.busy and time.monotonic()<until:
            root.update()
            time.sleep(.02)
        if faults or ui.busy or not ui.selected:raise RuntimeError(str(faults))
        r=store.result(ui.selected)
        if r["info"]["value"]!=275 or not r["reused"] or r["calls"]:raise RuntimeError("reuse")
        if faults:raise RuntimeError(str(faults))
        for project in ("A","B"):
            ui.project(project)
            ui.submit.invoke()
            until=time.monotonic()+20
            while ui.busy and time.monotonic()<until:
                root.update()
                time.sleep(.02)
            if faults or ui.busy:raise RuntimeError(str(faults))
            result=store.result(ui.selected)
            if result["status"]!="SOLVED" or result["reused"]!=(project=="B"):raise RuntimeError("receipt transfer")
            ui.apply.invoke()
            if project=="A":ui.save.invoke()
            ui.undo.invoke()
            if store.get(ui.selected)["status"]!="RESTORED":raise RuntimeError("receipt restore")
        ui.close()
        return dict(case="desktop_ui",programs=2,transfer=True,edition=EDITION,os=sys.platform,examples=tested,layout=layout,reused=275,restored=4)

def local_check(base):
    from .desk_kit import MODEL
    with tempfile.TemporaryDirectory(dir=base) as temp:
        db=Workspace(Path(temp))
        try:
            i=db.enqueue("work","도구가 있고 재료가 있으면 수업을 한다. 수업을 하지 않는다. 재료가 있다. 도구가 있나요?",model=MODEL)
            r=db.run(i)
            if r.get("info",{}).get("model")!="received" or r["info"].get("value")!="NO":raise RuntimeError(str(r)[:300])
            j=db.enqueue("draft","다음 공지를 한국어 한 문장으로 요약해 줘.",data="전시는 호수관에서 열립니다. 금요일 오전에 엽니다.",model=MODEL)
            d=db.run(j)
            if d["status"]!="DRAFT" or d["calls"]!=1:raise RuntimeError(str(d)[:300])
            return dict(case="kit_pass",os=sys.platform,verdict=r["info"]["value"],proposal=r["info"]["audit"]["proposal"],
                        decision=r["info"]["audit"]["decision"],draft=d["summary"][:200],calls=r["calls"]+d["calls"])
        finally:db.close()

def start():
    if len(sys.argv)==4 and sys.argv[1]=="--check-local":
        try:result=local_check(Path(sys.argv[2]))
        except Exception:
            import traceback
            result=dict(case="kit_error",error=traceback.format_exc()[-2100:])
        with Path(sys.argv[3]).open("x",encoding="utf8") as f:json.dump(result,f)
        return 0 if result["case"]=="kit_pass" else 1
    if sys.platform=="win32":
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    root=tk.Tk()
    if sys.argv[1:2]==["--self-check"]:
        try:result=check(root)
        except Exception:
            import traceback
            result=dict(case="desktop_error",error=traceback.format_exc()[-2000:])
        body=json.dumps(result,ensure_ascii=False)
        if len(sys.argv)==3:
            with Path(sys.argv[2]).open("x",encoding="utf8") as f:f.write(body)
        elif sys.stdout:print("R001 "+body)
        elif result["case"]=="desktop_ui":messagebox.showinfo("AXI","업무 검산과 사본 복구, 승인 경험 재사용을 확인했습니다.")
        else:messagebox.showerror("AXI",body)
        return 0 if result["case"]=="desktop_ui" else 1
    try:
        app=Desk(root,Workspace())
    except Exception as e:
        messagebox.showerror("AXI 시작 실패",str(e)[:250])
        return 1
    root.mainloop()
    return 0

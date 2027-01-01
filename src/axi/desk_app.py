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
        for kind in TYPES[:-1]:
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
            if kind=="settle":ui.save.invoke()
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
        ui.close()
        return dict(case="desktop_ui",edition=EDITION,os=sys.platform,examples=tested,layout=layout,reused=275,restored=2)

def start():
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
        elif result["case"]=="desktop_ui":messagebox.showinfo("AXI","네 업무와 사본 복구, 승인 경험 재사용을 확인했습니다.")
        else:messagebox.showerror("AXI",body)
        return 0 if result["case"]=="desktop_ui" else 1
    try:
        app=Desk(root,Workspace())
    except Exception as e:
        messagebox.showerror("AXI 시작 실패",str(e)[:250])
        return 1
    root.mainloop()
    return 0

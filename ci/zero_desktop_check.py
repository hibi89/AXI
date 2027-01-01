"""Interact with Tk on the hosted desktop and a virtual Ubuntu display."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"src"))
import tkinter as tk
from axi.zero_desktop import build
from axi.zero_counts import EXAMPLES as COUNT

def check():
    window=tk.Tk()
    errors=[]
    window.report_callback_exception=lambda *a:errors.append(str(a[1]))
    try:
        ui=build(window)
        window.update()
        def title():
            window.update()
            return ui["number"].cget("text")
        for screen in ("920x665","1100x745","740x575"):
            window.geometry(screen)
            window.update()
            for i,count in enumerate([5,4,6,5]):
                ui["fill"](i)
                assert title()==f"최대 {count}세트", (screen,i,title())
                assert ui["details"].winfo_height()>30 and ui["question"].winfo_height()>30
                assert str(ui["copy"]["state"])=="normal"
            ui["proposed"].insert(0,"77,77")
            assert title()=="—"
            ui["calculate"]()
            assert title()=="최대 5세트"
            assert "재고 부족" in ui["details"].get("1.0","end")
            ui["question"].insert("end"," 이것은 잘못된 요청")
            assert title()=="—"
            ui["calculate"]()
            assert title()=="계산 보류"
            assert str(ui["copy"]["state"])=="disabled"
            ui["fill"](None)
            assert title()=="—"
            for i,expected in enumerate(("5개","2칸","4개","9개","4회","2회","8회","11회")):
                ui["fill"](None)
                ui["question"].insert("end",COUNT[i])
                ui["calculate"]()
                assert title()==expected,(i,title())
                assert "계산 근거" in ui["details"].get("1.0","end")
        assert not errors,errors
        print("R001 "+json.dumps(dict(case="tk",os=sys.platform,geometry=3,examples=36,
            holds=3,stale_cleared=True,tk=window.tk.call("info","patchlevel"))))
    finally:
        window.destroy()

if __name__=="__main__":
    check()

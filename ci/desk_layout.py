"""Isolated test of desktop layout and command visibility at multiple dimensions."""
from pathlib import Path
import sys,os,time,io,tempfile,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"packaging")]
from axi.desk_ui import Desk,Workspace,tk,TYPES
from zero_build import emit
from PIL import ImageGrab

with tempfile.TemporaryDirectory() as tmp:
    root=tk.Tk()
    desk=Desk(root,Workspace(Path(tmp)/"check"))
    desk.mode.current(TYPES.index("repair"))
    desk.switch()
    desk.sample()
    desk.start()
    while desk.busy:
        root.update()
        time.sleep(.01)
    images=[]
    for width,height in [(900,630),(1180,790)]:
        root.geometry(f"{width}x{height}+0+0")
        root.update()
        time.sleep(.4)
        root.update()
        x,y=root.winfo_rootx(),root.winfo_rooty()
        boxes={}
        for name in ("submit","take","out","resume","data","tests","apply","kit"):
            widget=getattr(desk,name)
            boxes[name]=[widget.winfo_rootx()-x,widget.winfo_rooty()-y,widget.winfo_width(),widget.winfo_height(),widget.winfo_ismapped()]
        images.append([width,height,boxes])
        raw=io.BytesIO()
        ImageGrab.grab((x,y,x+width,y+height)).save(raw,format="PNG")
        emit("SCREEN"+str(width),raw.getvalue())
    print("R001 "+json.dumps(dict(case="desk_layout",boxes=images)))
    desk.close()

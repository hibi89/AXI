"""Windows relocation probe. Never publish a runtime from the runner."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT/"packaging"/"portable.py"
PROBE = """
import os, sys
def offline(event,args):
    if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
        os._exit(98)
sys.addaudithook(offline)
from pathlib import Path
import json, sqlite3, tkinter
root = Path.cwd().resolve()
sys.path.insert(0,str(root/"app"/"axi.pyz"))
from axi import ui, model
from axi.model import kit_check
tk = tkinter.Tcl()
tk.loadtk()
tk.withdraw()
tcl = Path(tk.eval("info library")).resolve()
widgets = Path(tk.eval("set tk_library")).resolve()
assert tcl == root/"runtime"/"tcl"/"tcl8.6", tcl
assert widgets == root/"runtime"/"tcl"/"tk8.6", widgets
desk = ui.Desk(tk)
tk.update()
desk.worker.shutdown()
tk.destroy()
result = kit_check()
assert sys.flags.isolated and sys.flags.no_site
assert all(Path(x).resolve().is_relative_to(root) for x in sys.path), sys.path
paths = [Path(m.__file__).resolve() for m in list(sys.modules.values()) if getattr(m,"__file__",None)]
outside = [x for x in paths if not x.is_relative_to(root)]
assert not outside, outside
print(json.dumps(dict(result=result, checked_modules=len(paths), location="moved")))
"""


class PersonalFolder(unittest.TestCase):
    @unittest.skipUnless(sys.platform=="win32","Windows private runtime")
    def test_moved_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src, dst = base/"old", base/"이동 사본 1"
            def call(command,*,cwd=base,env=None,code=0):
                run = subprocess.run(command,cwd=cwd,capture_output=True,env=env,timeout=90)
                self.assertEqual(run.returncode, code, (run.stdout[-240:],run.stderr[-1200:]))
                return json.loads(run.stdout)
            builder = [sys.executable,"-I","-B",str(BUILD)]
            receipt = call(builder+[str(src)])
            self.assertEqual(receipt["status"],"VERIFIED")
            self.assertEqual(call(builder+[str(src)],code=3)["status"], "HOLD")
            src.rename(dst)
            self.assertFalse(src.exists())
            verify = builder+[str(dst),"--verify",receipt["inventory"]]
            self.assertEqual(call(verify),receipt)
            from test_portable_powershell import compare
            ps = compare(self,dst,receipt["inventory"])
            self.assertEqual(ps["files"],receipt["files"])
            self.assertEqual(ps["inventory"],receipt["inventory"])
            entries = json.loads((dst/"inventory.json").read_bytes())["files"]
            self.assertFalse(any("site-packages" in n or "__pycache__" in n or n.startswith(".axi/") for n in entries))
            env = {k:v for k,v in os.environ.items() if k.upper() in
                   {"SYSTEMROOT","WINDIR","SYSTEMDRIVE","TMP","TEMP","COMSPEC","PATHEXT"}}
            env.update(PATH=str(Path(os.environ["SYSTEMROOT"])/"System32"),
                       PYTHONHOME=str(src),PYTHONPATH=str(src),
                       TCL_LIBRARY=str(src),TK_LIBRARY=str(src))
            launched = call([os.environ["COMSPEC"],"/d","/c","Check.cmd"],cwd=dst,env=env)
            isolated = dict(env,TCL_LIBRARY=str(dst/"runtime/tcl/tcl8.6"),TK_LIBRARY=str(dst/"runtime/tcl/tk8.6"))
            direct = [str(dst/"runtime/python.exe"),"-I","-B","-X","utf8"]
            observation = call(direct+["-c",PROBE],cwd=dst,env=isolated)
            for result in (launched,observation["result"]):
                self.assertEqual(result["status"],"BASIC_ONLY")
                self.assertEqual(result["runtime"]["desktop"],"PASS")
                self.assertEqual(result["runtime"]["database"],"PASS")
                self.assertEqual(result["model_calls"],0)
                self.assertEqual(len(result["checks"]),5)
                self.assertTrue(all(x["status"]=="PASS" for x in result["checks"].values()))
            self.assertEqual(call(verify),receipt)
            for name in ("app/axi.pyz","inventory.json"):
                file = dst/name
                raw = file.read_bytes()
                file.write_bytes(raw+b"!")
                self.assertEqual(call(verify,code=3)["status"],"HOLD")
                file.write_bytes(raw)
            extra = dst/"extra.txt"
            extra.write_text("unexpected")
            self.assertEqual(call(verify,code=3)["status"],"HOLD")
            extra.unlink()
            required = dst/"runtime/python311._pth"
            raw = required.read_bytes()
            required.unlink()
            self.assertEqual(call(verify,code=3)["status"],"HOLD")
            required.write_bytes(raw)
            self.assertEqual(call(verify),receipt)
            print("WINDOWS_FOLDER",json.dumps(dict(receipt,modules=observation["checked_modules"],
                  powershell=ps["files"],basic=len(launched["checks"]),desktop="PASS",database="PASS",model_calls=0,
                  tamper_holds=4,bytes=sum((dst/n).stat().st_size for n in entries))),flush=True)

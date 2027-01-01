"""Reproducible source zip and optional Windows native bundle."""
import hashlib,sys,os,json,shutil,subprocess,tempfile,zipfile,io
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"packaging")]
from zero_work_build import old,FILES
from axi.desk_engine import EDITION

DIR=ROOT/"packaging"/"desk"
ENTRY=b"from axi.desk_app import start\nraise SystemExit(start())\n"
MODULES=old.FILES+FILES+("node","repair","backend","desk_mission","desk_sections","desk_route","desk_kit","desk_engine","desk_repair","desk_store","desk_ui","desk_app")

def hashof(blob):return hashlib.sha256(blob).hexdigest()

def package(native=None):
    files={"axi/"+key+".py":old.text(ROOT/"src"/"axi"/(key+".py")).encode() for key in MODULES}
    files["__main__.py"]=ENTRY
    items={"AXI.pyz":old.archive(files),"START.txt":b"\xef\xbb\xbf"+old.text(DIR/"START.md").replace("\n","\r\n").encode(),
           "AXI.cmd":old.text(DIR/"AXI.cmd").replace("\n","\r\n").encode("ascii"),
           "Install.cmd":old.text(DIR/"Install.cmd").replace("\n","\r\n").encode("ascii")}
    if native:
        items["AXI.exe"]=native
        notices=[]
        for p in [Path(sys.base_prefix)/"LICENSE.txt",*sorted((Path(sys.base_prefix)/"tcl").glob("*/license.terms"))]:
            if p.is_file():notices.append(p.parent.name+" / "+p.name+"\n"+p.read_text(encoding="utf-8",errors="replace"))
        import importlib.metadata
        for dep in ("pyinstaller","pyinstaller-hooks-contrib"):
            dist=importlib.metadata.distribution(dep)
            for f in dist.files or ():
                if f.name.upper().startswith(("LICENSE","COPYING")):
                    notices.append(dep+"\n"+dist.locate_file(f).read_text(encoding="utf-8",errors="replace"))
        items["NOTICES.txt"]=("\n\n".join(notices)).encode("utf-8")
    items["SHA256SUMS.txt"]="".join(hashof(v)+"  "+k+"\n" for k,v in sorted(items.items())).encode()
    return items

def native_exe(tmp):
    entry=tmp/"main.py"
    entry.write_bytes(ENTRY)
    subprocess.run([sys.executable,"-I","-m","PyInstaller","--clean","--noconfirm","--onefile","--windowed","--noupx",
                    "--name","AXI","--paths",str(ROOT/"src"),"--distpath",str(tmp/"bin"),"--log-level","WARN",str(entry)],
                    cwd=tmp,check=True)
    return (tmp/"bin"/"AXI.exe").read_bytes()

def build():
    windows=sys.platform=="win32"
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t)
        path=tmp/"작업 폴더 & sample"
        path.mkdir()
        frozen="--native" in sys.argv
        native=native_exe(tmp) if frozen else None
        items=package(native)
        bundle=old.archive(items)
        if "--dist" in sys.argv:
            expected=ROOT/"desk-dist"/"0.9.1"/"AXI-Python.zip"
            assert expected.read_bytes()==bundle
        with zipfile.ZipFile(io.BytesIO(bundle)) as z:
            assert not z.testzip()
            z.extractall(path)
        for name,v in items.items():
            assert (path/name).read_bytes()==v
        for tag,cmd in [("pyz",[sys.executable,"-I","-B","-X","utf8",str(path/"AXI.pyz")])]+(
                    [("exe",[str(path/"AXI.exe")])] if frozen else []):
            report=path/(tag+".json")
            result=subprocess.run(cmd+["--self-check",str(report)],cwd=path,timeout=120)
            if report.is_file():
                record=json.loads(report.read_bytes())
                print("R001 "+json.dumps(dict(record,kind=tag)))
                assert record.get("case")=="desktop_ui"
            result.check_returncode()
            assert report.is_file()
        print("R001 "+json.dumps(dict(case="bundle",sha=hashof(bundle),size=len(bundle),os=sys.platform,
                exe=hashof(native) if native else None,edition=EDITION)))
        if frozen:
            dst=Path(os.environ["RUNNER_TEMP"])/"ship"
            dst.mkdir()
            for k,v in items.items():(dst/k).write_bytes(v)
            if "--emit" in sys.argv:old.emit("DESKNATIVE",bundle)
        elif "--emit" in sys.argv:old.emit("DESK",bundle)

if __name__=="__main__":build()

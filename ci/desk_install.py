"""Run the installer from the actual extracted directory under the hosted disposable account."""
import os,sys,subprocess,json,hashlib
from pathlib import Path

def verify():
    assert os.environ["RUNNER_ENVIRONMENT"]=="github-hosted" and os.name=="nt"
    src=Path(os.environ["RUNNER_TEMP"])/"ship"
    r=subprocess.run(["cmd.exe","/d","/c","Install.cmd"],cwd=src,input=b"\n",timeout=75)
    assert r.returncode==0
    base=Path(os.environ["LOCALAPPDATA"])/"IL-LABS"/"AXI"
    dest,=base.glob("App-0.9-*")
    assert all((dest/p.name).read_bytes()==p.read_bytes() for p in src.iterdir())
    script="""$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Programs')) 'AXI - IL LABS.lnk')); if($s.TargetPath -ne $env:TEST_TARGET){exit 2}"""
    subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",script],env=dict(os.environ,TEST_TARGET=str(dest/"AXI.exe")),check=True)
    report=base/"result.json"
    subprocess.run([str(dest/"AXI.exe"),"--self-check",str(report)],cwd=base,check=True,timeout=90)
    result=json.loads(report.read_bytes())
    assert result["reused"]==275
    print("R001 "+json.dumps(dict(case="desk_installed",shortcut=True,files=len(list(src.iterdir())),result=result)))

if __name__=="__main__":verify()

"""Build independently on every host. Pass only synthetic job outputs, never Python files."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def call(args, **opts):
    result = subprocess.run(args,capture_output=True,timeout=90,**opts)
    if result.returncode:
        print("relay failure",result.returncode,result.stderr.decode("utf8","replace")[-900:])
        raise SystemExit(1)
    return json.loads(result.stdout)


def main(phase):
    assert phase in ("send","receive","review") and sys.flags.optimize == 0
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)/("휴대 AXI "+phase)
        build = call([sys.executable,"-I","-B",str(ROOT/"packaging/portable.py"),str(folder)])
        reference = os.environ.get("AXI_REFERENCE") if phase!="send" else build["inventory"]
        assert build["inventory"] == reference, "runtime differs"
        verifier = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
        verified = call([str(verifier),"-NoProfile","-NonInteractive","-File",
                         str(ROOT/"packaging/verify-portable.ps1"),"-Folder",str(folder),"-Inventory",reference])
        assert verified["status"]=="VERIFIED" and verified["files"]==build["files"]
        clean = {k:v for k,v in os.environ.items() if k.upper() in
                 {"SYSTEMROOT","WINDIR","SYSTEMDRIVE","TMP","TEMP","COMSPEC","PATHEXT"}}
        clean.update(PATH=str(Path(os.environ["SYSTEMROOT"])/"System32"),
                     TCL_LIBRARY=str(folder/"runtime/tcl/tcl8.6"),TK_LIBRARY=str(folder/"runtime/tcl/tk8.6"))
        cmd = [str(folder/"runtime/python.exe"),"-I","-B","-X","utf8"]
        kit = call(cmd+["app/axi.pyz","kit-check"],cwd=folder,env=clean)
        assert kit["status"]=="BASIC_ONLY" and kit["model_calls"]==0
        assert kit["runtime"]["desktop"]=="PASS" and kit["runtime"]["database"]=="PASS"
        assert len(kit["checks"])==5 and all(x["status"]=="PASS" for x in kit["checks"].values())
        incoming = {k:os.environ.get("AXI_"+k.upper(),"") for k in ("payload","fingerprint","proof","warning")}
        answer = call(cmd+[str(ROOT/"ci/relay_worker.py"),phase],cwd=folder,env=clean,
                      input=json.dumps(incoming).encode())
        values = answer["outgoing"]
        if phase=="send":
            values.update(reference=reference)
        assert set(values) == {"send":{"payload","fingerprint","proof","reference"},
                               "receive":{"warning"},"review":set()}[phase]
        with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
            for key,value in values.items():
                assert value.isascii() and value.isprintable() and len(value)<31500
                print(key+"="+value,file=f)
        print("HOST_RELAY",json.dumps(dict(answer["facts"],inventory=reference,files=build["files"],
                                          bundle=build["bundle"],python=build["python"],kit=5,
                                          windows_build=sys.getwindowsversion().build)))


if __name__=="__main__":
    main(sys.argv[1])

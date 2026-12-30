"""Disposable Linux-only fixture runner. Parent receives at most 4096 bytes per stream."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic,sleep
from subprocess import run,Popen,DEVNULL,TimeoutExpired
import json
import sys
from axi.task import require,relative

HERE = Path(__file__).resolve().parent


def build(tmp):
    require(sys.platform=="linux","isolation unavailable")
    lib = Path(tmp).resolve()/"scope.so"
    run(["cc","-Wall","-Wextra","-Werror","-O2","-fPIC","-shared",
         str(HERE/"mission_scope.c"),"-o",str(lib)],timeout=25,check=True)
    return lib


def execute(lib,data,project="A",stage="original",op="run",timeout=4):
    require(sys.platform=="linux" and __debug__,"isolation unavailable")
    require(project in ("A","B") and stage in ("original","revised"),"fixture")
    require(set(data)<={"readable","settle.py","lib/reconcile.py","input.csv","imports/invoices.json"}
            and sum(len(v) for v in data.values())<=16384,"inputs")
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        folder = base/"copy"
        folder.mkdir()
        for name,value in data.items():
            path = folder/relative(name)
            path.parent.mkdir(exist_ok=True)
            with path.open("xb") as h:
                h.write(value)
        (base/"outside").write_bytes(b"synthetic")
        out,err = base/"result",base/"error"
        state = None
        args = [sys.executable,"-I","-B","-S",str(HERE/"mission_child.py"),str(lib),op,project,stage]
        with out.open("xb") as f,err.open("xb") as e,Popen(args,cwd=folder,env={"LANG":"C.UTF-8"},
                stdin=DEVNULL,stdout=f,stderr=e,close_fds=True) as child:
            try:
                if op=="cancel":
                    end = monotonic()+timeout
                    while child.poll() is None and not out.stat().st_size and monotonic()<end:
                        sleep(0.01)
                    if child.poll() is None and out.read_bytes()==b'"READY"\n':
                        child.terminate()
                        state = "CANCELLED"
                child.wait(timeout)
            except TimeoutExpired:
                child.kill()
                child.wait()
                state = "TIMEOUT"
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait()
        require((base/"outside").read_bytes()==b"synthetic" and not (folder/"write-test").exists(),"boundary")
        require(all((folder/n).read_bytes()==b for n,b in data.items()),"modified fixture")
        if state:
            return state,None
        if out.stat().st_size>=4096 or err.stat().st_size>=4096:
            return "OVERFLOW",None
        if child.returncode:
            if b"not a reviewed program" in err.read_bytes():
                return "REJECTED",None
            raise RuntimeError(err.read_bytes()[-480:])
        return "DONE",json.loads(out.read_bytes())

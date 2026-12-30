"""Linux child. Run only the two reviewed, byte-pinned settlement fixtures, never caller code."""
import csv
import ctypes
import io
import json
import os
from pathlib import Path
import resource
import sys
from contextlib import redirect_stdout
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from axz_p84 import block
from axi.repair import PROJECTS

def enter(lib):
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(2,2))
    resource.setrlimit(resource.RLIMIT_AS,(160<<20,160<<20))
    resource.setrlimit(resource.RLIMIT_FSIZE,(4096,4096))
    resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
    confine = ctypes.CDLL(lib).confine
    confine.restype = ctypes.c_int
    block()
    abi = confine()
    if abi<3:
        raise RuntimeError("isolation unavailable: "+str(abi))
    for probe in (lambda:Path("../outside").read_bytes(),lambda:Path("write-test").write_bytes(b"x")):
        try:
            probe()
        except PermissionError:
            continue
        raise AssertionError("filesystem scope was not enforced")
    return abi

def pinned(project,stage):
    path,source,*_ = PROJECTS[project]
    old,new = {"A":('key = row["receipt"]','key = (row["vendor"], row["receipt"])'),
               "B":('reference = item["ref"]','reference = (item["shop"], item["ref"])')}[project]
    assert source.count(old)==1 and stage in ("original","revised")
    if stage=="revised":
        source = source.replace(old,new)
    if Path(path).read_bytes()!=source.encode("ascii"):
        raise ValueError("not a reviewed program")
    return source


def main():
    lib,op,project,stage = sys.argv[1:]
    abi = enter(lib)
    if op=="probe":
        print(json.dumps(dict(abi=abi,read=Path("readable").read_text(),forbidden=2)))
        return
    if op=="memory":
        try:
            bytearray(192<<20)
        except MemoryError:
            print('"MEMORY"')
            return
        raise AssertionError("memory cap")
    if op=="timeout":
        time.sleep(12)
        return
    if op=="cancel":
        print('"READY"',flush=True)
        time.sleep(12)
        return
    if op=="overflow":
        os.write(1,b"x"*8192)
        return
    if op!="run":
        raise ValueError("operation")
    # Compile the fixed, independently reconstructed constant only.
    pinned_source = pinned(project,stage)
    out = io.StringIO()
    with redirect_stdout(out):
        exec(compile(pinned_source,"<reviewed fixture>","exec"),{"__name__":"__main__"})
    result = json.loads(out.getvalue())
    assert type(result) is list and len(result)==3
    print(json.dumps(result))


if __name__=="__main__":
    if not __debug__ or sys.platform!="linux":
        raise SystemExit(3)
    main()

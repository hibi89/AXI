"""Build once, move only the zipapp, restart from a different directory, and check stale answers."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import subprocess
import sys
from axz_p64 import emit
from build_axi_kit import build

ROOT = Path(__file__).resolve().parent


def start(cwd,*args,data=b"",status=0):
    proc = subprocess.run([sys.executable,"-I","-B",*map(str,args)],input=data,
                          capture_output=True,timeout=30,cwd=cwd)
    assert proc.returncode==status,(proc.returncode,proc.stderr[-600:])
    return proc.stdout


def inspect(home):
    path = home/"axi-review.pyz"
    builder = ROOT/"build_axi_kit.py"
    code = start(home,builder)
    expected = build()
    checksum = hashlib.sha256(expected).hexdigest()
    assert path.read_bytes()==expected and checksum.encode() in code
    start(home,builder,status=1)
    assert path.read_bytes()==expected
    dest = home/"다른 위치"
    dest.mkdir()
    kit = dest/"악시 검토.pyz"
    path.rename(kit)
    def call(*args,data=None,status=0):
        raw = data if type(data) is bytes else (b"" if data is None else json.dumps(data).encode())
        return json.loads(start(home,kit,*args,data=raw,status=status))
    demo = call("--demo")
    assert demo==call("--demo") and demo["window"]==3
    for key in ("settlement","window"):
        example = call("--example",key)
        out = call(data=example)
        assert out["task"]==key and out["status"]=="REVIEW"
        if key=="settlement":
            assert out["result"]["sample"]["after"]["total_cents"]==200
        else:
            example["request"]="최근 구간의 개수를 구해 줘"
            q = call(data=example,status=3)
            assert q["status"]=="CHOOSE"
            example["answers"] = dict(reference=q["result"]["reference"],include=[True,False])
            assert call(data=example)["result"]["value"]==2
            example["input"]["times"].append(9)
            assert call(data=example,status=3)["status"]=="HOLD"
    for bad in (b'{"spec":{},"spec":{}}',b" "*65537,b"null",b"\xff",
                dict(input={},request="a",spec={}),dict(spec=None),dict(extra=1)):
        assert call(data=bad,status=3)["status"]=="HOLD"
    assert call("--example","bad",status=3)["status"]=="HOLD"
    assert list(home.iterdir())==[dest] and list(dest.iterdir())==[kit] and kit.read_bytes()==expected
    emit(method="portable_review",tested=17,missed=0,sha256=checksum,size=len(expected),demo=demo)


def run():
    with TemporaryDirectory() as tmp:
        inspect(Path(tmp).resolve())

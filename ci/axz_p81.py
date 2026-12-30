"""Actual subprocess prompts including stale responses, no owner machine."""
import json
from pathlib import Path
from itertools import product
import subprocess
import sys
from tempfile import TemporaryDirectory
from axz_p64 import emit
import axi_window as window

ENTRY = Path(window.__file__).resolve()
DEMO = dict(request="최근 구간의 개수를 구해 줘. 시작 제외, 끝 포함",
            input=dict(times=[4,5,6,8,9,8],end=8,width=3,unit="분"))


def run_cli(root,data):
    raw = data if type(data) is bytes else window.canonical(data).encode("ascii")
    proc = subprocess.run([sys.executable,"-I","-B",str(ENTRY)],input=raw,capture_output=True,
                          timeout=10,cwd=root)
    assert not proc.stderr and not list(root.iterdir())
    v = json.loads(proc.stdout)
    assert proc.returncode==(0 if v["status"]=="REVIEW" else 3) and v["effects"]==[]
    return v


def run():
    n = 0
    for op in window.OPS:
        for left,right in product((False,True),repeat=2):
            spec = dict(DEMO,request=f"최근 구간의 {op} 확인해 줘")
            question = window.examine(spec)
            assert question["status"]=="CHOOSE" and len(question["questions"])==2
            answers = dict(reference=question["reference"],include=[left,right])
            for seq in ([],[5,8],[6],[4,6,8,6,5,4,9],[0,-1,2],[8,8,8]):
                x = dict(spec["input"],times=seq)
                altered = dict(spec,input=x)
                answers["reference"] = window.examine(altered)["reference"]
                actual = window.examine(dict(altered,answers=answers))
                elements = [v for v in seq if v in range(5+int(not left),8+int(right))]
                expected = {"개수":len(elements),"목록":elements,"합계":sum(elements),"존재 여부":bool(elements)}[op]
                assert window.canonical(actual["value"])==window.canonical(expected)
                n += 1
    emit(method="boundary_semantics",tested=n,missed=0)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        call = lambda x:run_cli(root,x)
        demo = json.loads(ENTRY.with_name("axi_window_example.json").read_bytes())
        assert demo==DEMO
        a = call(demo)
        assert a["value"]==3
        b = dict(DEMO,request="최근 구간의 개수를 구해 줘",prior=a["card"])
        q = call(b)
        assert q["status"]=="CHOOSE"
        answer = dict(reference=q["reference"],include=[True,False])
        v = call(dict(b,answers=answer))
        assert v["value"]==2 and v["prior_match"] is False
        cases = [dict(b,answers=answer,input=dict(b["input"],end=9)),
                 dict(b,answers=answer,prior=dict(a["card"],bounds=[True,True])),
                 dict(b,answers=answer,input=dict(b["input"],unit="초")),
                 dict(b,answers=dict(answer,include=[1,0])),
                 dict(b,input=dict(b["input"],times=[True])),
                 dict(b,input=dict(b["input"],width=0)),
                 dict(b,request=b["request"]+". 원본 삭제"),
                 dict(DEMO,answers=answer),dict(b,extra=0),
                 b'{"x":1,"x":2}',b"{}",b"["*2000,b" "*65537,b"\xff"]
        for data in cases:
            stop = call(data)
            assert stop["status"]=="HOLD" and "value" not in stop
        emit(method="interactive_cli",tested=len(cases)+3,missed=0,
             value1=a["value"],value2=v["value"],question=q["questions"])

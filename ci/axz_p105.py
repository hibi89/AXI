"""Recompute the public trial index and cost/coverage from the saved paired rows."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import re
from axz_p64 import emit
from build_axi_kit import build
from axz_p97 import EXPECTED

ROOT = Path(__file__).resolve().parents[1]


def read(n):
    return (ROOT/n).read_bytes().replace(b"\r\n",b"\n")


def paired(group,known,repeats=2):
    by = {x["method"]:x for x in group}
    for trial in range(repeats):
        ids = None
        for mode in ("model","hybrid"):
            name = mode+str(trial)
            raw = [r for i in range(0,40,8) for r in by[name+"_"+str(i)]["rows"]]
            result = by[name]
            current = [x[0] for x in raw]
            assert len(set(current))==len(current)==40
            if ids is not None:
                assert ids==current
            ids = current
            extra = by["manifest"]["setup_ms"] if name=="hybrid0" else 0
            assert abs(result["ms"]-sum(x[5] for x in raw)-extra)<.011
            assert result["calls"]==sum(x[4] for x in raw)
            assert result["faults"]==sum(x[7] is not None for x in raw)
            assert result["missed"]==sum(x[2]!=x[3] for x in raw)
            assert result["known"]==sum(x[2]==x[3] and x[0] in known for x in raw)
            assert result["unseen_registry"]==sum(x[2]==x[3] and x[0] not in known for x in raw)
            for r in raw:
                local = mode=="hybrid" and r[0] in known
                assert r[4]==int(not local)
                route = ("compiled-reuse" if trial else "axnode") if local else "unverified"
                assert r[1]==route


def run():
    docs = read("docs/AXI_METHOD_LAB.md").decode()
    runs = list(dict.fromkeys(re.findall(r"\.\./reports/(\d+)/summary.md",docs)))
    records = {}
    index = []
    for rid in runs:
        path = "reports/"+rid+"/"
        summary = read(path+"summary.md").decode()
        n = int(re.match(r"# AXZ-P(\d+)",summary)[1])
        if n>103:
            continue
        obs = read(path+"observations.json")
        data = json.loads(obs)
        assert n not in records and data["commit"] in summary
        assert re.fullmatch("[0-9a-f]{40}",data["commit"])
        assert data["url"].endswith("/actions/runs/"+rid) and data["url"] in summary
        assert (ROOT/"ci"/f"axz_p{n:02}.py").is_file()
        assert len(data["jobs"])==2
        assert {j["name"] for j in data["jobs"]}=={"compare (ubuntu-24.04)","compare (windows-2022)"}
        for j in data["jobs"]:
            expected = "failure" if n==100 and "windows" in j["name"] else "success"
            assert j["conclusion"]==expected and j["observations"]
        records[n] = data
        index.append([n,rid,data["commit"],hashlib.sha256(obs).hexdigest()])
    assert set(records)==set(range(4,104))
    known = {r[0] for r in records[69]["jobs"][0]["observations"][1]["rows"]}
    assert len(known)==10
    for job in records[101]["jobs"]:
        paired(job["observations"],known)
    for job in records[102]["jobs"]:
        if "windows" in job["name"]:
            paired(job["observations"],known,1)
    kit = (ROOT/"reports/52731637713/axi-review.pyz").read_bytes()
    assert kit==build() and hashlib.sha256(kit).hexdigest()==EXPECTED
    index_hash = hashlib.sha256(json.dumps(sorted(index),separators=(",",":")).encode()).hexdigest()
    emit(method="evidence_integrity",tested=len(index),missed=0,index=index_hash,kit=EXPECTED,
         jobs=2*len(index),paired_task_rows=400,prior_failures=len(set(re.findall(r"실패 (\d+)",docs))))

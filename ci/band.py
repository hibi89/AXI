"""Teach explicit missing information, keep the failure and test five other inputs."""
from contextlib import chdir
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from label_study import offline, pair, ROOT


CART = Path.cwd()/"fixtures/cart.json"
SEED = "eba0d6fb15ac583e505923c960548fe85b13f199"
CURRENT = ROOT/"packaging"/"AXI-0cb76c4.zip"
CURRENT_HASH = "d83c00bd5b06e602baea0cd723b038d60e430af134094682327473738d403c71"


def challenge(kind, edge):
    from axi import registry, storage, transform
    from axi.__main__ import automatic

    def expected(x):
        total = sum(x["prices"])
        result = max(0, total-x["discount"])
        if kind == "cap":
            return min(result, edge)
        if kind == "interval":
            return max(0, result-int(edge <= total <= (200 if edge == 101 else edge+50)))
        return result

    training = [pair(3,[12,8],3),pair(3,[1],4),pair(3,[9,5,1],3)]
    task = json.loads(CART.read_bytes())
    task["case"] = training[0][0]
    for x,y in training:
        assert expected(x)==y
    proposed = transform.induce(task,training)
    key = transform.induce(task,training,proposed["evidence"])["node"]
    checksum = registry.search(key)[0]["sha256"]
    ref = key,1,checksum
    original = transform.lesson_challenge(*ref)
    edge_case = dict(prices=[edge+3],discount=1)
    answers = [expected(v) for v in original["cases"]]
    reject = transform.check_lesson(*ref,original,answers,extra=[edge_case,expected(edge_case)])
    assert reject["state"]=="quarantined" and reject["errors"]==[[4,"mismatch"]]
    preview=transform.pin_rejected(*ref)
    transform.pin_rejected(*ref,approve=preview["evidence"])
    inside=dict(prices=[edge+19,2],discount=2)
    training.append([inside,expected(inside)])
    args=dict(ceiling=edge) if kind=="cap" else dict(band=[edge,edge+50,1])
    proposal=transform.induce(task,training,**args)
    assert proposal["status"]=="PROPOSED",proposal
    draft=transform.induce(task,training,proposal["evidence"],**args)
    assert draft["status"]=="DRAFT" and draft["version"]==2
    ref=key,2,registry.search(key)[1]["sha256"]
    q=transform.review_challenge(*ref)
    assert q["pinned"]==[[edge_case,expected(edge_case)]] and not q["reask"]
    result=transform.check_lesson(*ref,q,[expected(x) for x in q["cases"]],reanswers=[])
    assert result["state"]=="validated" and result["n"]==5 and not transform.lookup(task)
    registry.change(key,2,"promote","synthetic")
    if kind=="cap":
        inputs=[(edge+1,2),(edge+2,2),(edge+3,2),(edge+12,2),(5,7)]
    else:
        inputs=[(n,2) for n in [edge-1,edge,edge+12,edge+50,edge+51]]
    checks=[]
    for total,scalar in inputs:
        x=dict(prices=[1,total-1],discount=scalar)
        assert x not in original["cases"]+q["cases"]+[edge_case]+[v for v,_ in training]
        rid=storage.submit(dict(task,case=x))
        events=automatic(rid)["events"]
        assert events[-1]["state"]=="COMPLETED"
        detail=events[-2]["detail"]
        y=json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())["value"]
        checks.append(dict(x=x,expected=expected(x),value=y,route=detail["route"],calls=detail["model_calls"]))
    return dict(kind=kind,edge=edge,given=args,initial=reject["state"],state=result["state"],
                trained=len(training),verified=result["n"],checks=checks)


def probe():
    sys.addaudithook(offline)
    sys.path.insert(0,str(Path("axi.pyz").resolve()))
    from axi import model, transform
    model.Ollama.generate = lambda *a,**kw: sys.exit(97)
    assert str(transform.__file__).startswith(str(Path("axi.pyz").resolve()))
    points = random.Random(SEED).sample(range(201,100000),24)
    groups = [("cap",50000)]
    groups.extend(("cap" if i < 12 else "interval",n) for i,n in enumerate(points))
    for kind,edge in groups:
        with TemporaryDirectory() as tmp,chdir(tmp):
            row=challenge(kind,edge)
            print("BAND_ROW",json.dumps(row),flush=True)
            assert all(x["expected"]==x["value"] and x["route"]=="L2" and x["calls"]==0 for x in row["checks"])


if __name__ == "__main__":
    assert sys.flags.optimize == 0
    if len(sys.argv)>1:
        probe()
    else:
        assert hashlib.sha256(CURRENT.read_bytes()).hexdigest() == CURRENT_HASH
        with TemporaryDirectory() as tmp:
            with zipfile.ZipFile(CURRENT) as z:
                for name in ("axi.pyz","fixtures/cart.json"):
                    z.extract(name,tmp)
            subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"probe"],
                           cwd=tmp,check=True,timeout=390)

"""Measure recurrence of a rejected lesson after re-teaching."""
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
CURRENT = ROOT/"packaging"/"AXI-e3be818.zip"
CURRENT_HASH = "bcbd0b83d50fd2a125cc82817efe40d0e187b6d35bee24e2f96dfd0052d1d390"


def challenge(kind, edge, variant):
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
    if variant=="pinned":
        preview = transform.pin_rejected(*ref)
        assert preview["pairs"]==[[edge_case,expected(edge_case)]]
        transform.pin_rejected(*ref,approve=preview["evidence"])
    second = transform.induce(task,training,proposed["evidence"])
    assert second["version"]==2
    ref = key,2,registry.search(key)[1]["sha256"]
    if variant in ("reask","wrong"):
        data = transform.review_challenge(*ref)
        assert data["reask"] == [edge_case] and not data.get("pinned")
        value = expected(edge_case) if variant=="reask" else edge+2
        assert (value==expected(edge_case)) == (variant=="reask")
        result = transform.check_lesson(*ref,data,[expected(v) for v in data["cases"]],reanswers=[value])
        with registry.registry() as db:
            assert not transform.regressions(db,key)
        assert transform.lookup(task) is None
    else:
        data = transform.lesson_challenge(*ref)
        result = transform.check_lesson(*ref,data,[expected(v) for v in data["cases"]])
    x = dict(prices=[edge+12],discount=2)
    assert x not in data["cases"] and x!=edge_case
    actual = route = calls = None
    if result["state"] == "validated":
        registry.change(key,2,"promote","synthetic")
        rid = storage.submit(dict(task,case=x))
        events = automatic(rid)["events"]
        assert events[-1]["state"] == "COMPLETED"
        detail = events[-2]["detail"]
        route, calls = detail["route"], detail["model_calls"]
        assert route == "L2" and calls == 0
        actual = json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())["value"]
    else:
        assert result["state"] == "quarantined"
    return dict(kind=kind,edge=edge,arm=variant,n=result["n"],state=result["state"],
                test=x,expected=expected(x),actual=actual,route=route,calls=calls,
                wrong=route is not None and actual != expected(x))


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
        for arm in ("base","pinned","reask","wrong"):
            with TemporaryDirectory() as tmp,chdir(tmp):
                print("REASK_ROW",json.dumps(challenge(kind,edge,arm)),flush=True)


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

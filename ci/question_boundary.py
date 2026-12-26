"""Replay optional edge checks end to end against the frozen package."""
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
CURRENT = ROOT/"packaging"/"AXI-caa863f.zip"
CURRENT_HASH = "083920ce83a5a514378a47d428643a3a3487d3b7f4e3e6d07fa21876103a8482"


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
    checks = transform.lesson_challenge(key,1,checksum)["cases"]
    assert len(checks) == 4
    if variant == "B":
        checks.append(dict(prices=[100001,19],discount=5))
    if variant == "C":
        checks.append(dict(prices=[edge+3],discount=1))
    x = dict(prices=[edge+12],discount=2)
    assert x not in checks and x not in [r[0] for r in training]
    result = registry.verify(key,1,[[v,expected(v)] for v in checks])
    actual = route = calls = None
    if result["state"] == "validated":
        registry.change(key,1,"promote","synthetic")
        rid = storage.submit(dict(task,case=x))
        events = automatic(rid)["events"]
        assert events[-1]["state"] == "COMPLETED"
        detail = events[-2]["detail"]
        route, calls = detail["route"], detail["model_calls"]
        assert route == "L2" and calls == 0
        actual = json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())["value"]
    else:
        assert result["state"] == "quarantined"
    return dict(kind=kind,edge=edge,arm=variant,n=len(checks),state=result["state"],
                test=x,expected=expected(x),actual=actual,route=route,calls=calls,
                wrong=route is not None and actual != expected(x))


def probe():
    sys.addaudithook(offline)
    sys.path.insert(0,str(Path("axi.pyz").resolve()))
    from axi import model, transform
    model.Ollama.generate = lambda *a,**kw: sys.exit(97)
    assert str(transform.__file__).startswith(str(Path("axi.pyz").resolve()))
    points = random.Random(SEED).sample(range(201,100000),24)
    groups = [("control",304),("cap",50),("cap",50000),("interval",101)]
    groups.extend(("cap" if i < 12 else "interval",n) for i,n in enumerate(points))
    for kind,edge in groups:
        for arm in "ABC":
            with TemporaryDirectory() as tmp,chdir(tmp):
                print("EDGE_RESULT",json.dumps(challenge(kind,edge,arm)))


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
                           cwd=tmp,check=True,timeout=210)

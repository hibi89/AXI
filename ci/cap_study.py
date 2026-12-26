"""Run both installed artifacts in disposable data directories with no network or inference."""
from contextlib import chdir
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CART = Path.cwd()/"fixtures/cart.json"
SEED = "425da0d4129ff0ed9600b05b0eb7dbaa4dded016"
BUNDLES = {
    "base": ("AXI-2529018.zip","efb3c1fae9ecffe99808e675782e548c8f65b8c38b21f2cc30bce8b9fa7e913d"),
    "ceiling": ("AXI-314404f.zip","81cd3a865ac2d109753982e7dd254170aae4299273c340a5c77472319883e632"),
}


def trial(arm, limit, rule):
    from axi import registry, storage, transform
    from axi.__main__ import automatic

    def expected(x):
        amount = 0
        for n in x["prices"]:
            amount += n
        if rule == 1:
            amount += x["discount"]
        if rule in (2,3):
            amount -= x["discount"]
        if rule == 3 and amount < 0:
            amount = 0
        return limit if amount > limit else amount

    train = []
    for values,k in (([1],2),([1],0),([],0),([limit+9],3),([0],1),([0],0),([2],1)):
        x = dict(prices=values,discount=k)
        train.append([x,expected(x)])
    task = json.loads(CART.read_bytes())
    task["case"] = train[0][0]
    task["objective"] = task["requirements"][0]["text"] = f"Synthetic sum variant {rule} with limit {limit}"
    options = {} if arm=="base" else {"ceiling":limit}
    result = transform.induce(task,train,**options)
    row = dict(arm=arm,limit=limit,rule=rule,calls=result["model_calls"],outputs=[])
    if result["status"]=="HOLD":
        assert not registry.search("")
        return dict(row,status="hold",reason=result["reason"])
    assert result["status"]=="PROPOSED"
    node = transform.induce(task,train,result["evidence"],**options)["node"]
    ref = node,1,registry.search(node)[0]["sha256"]
    questions = transform.lesson_challenge(*ref)
    checks = questions["cases"]
    assert len(checks)==4 and all(x not in [p[0] for p in train] for x in checks)
    row["checks"] = [[x,expected(x)] for x in checks]
    result = transform.check_lesson(*ref,questions,[expected(x) for x in checks])
    if result["state"]!="validated":
        assert result["state"]=="quarantined"
        return dict(row,status="quarantined")
    registry.change(node,1,"promote","synthetic")
    for values,k in (([limit-1,1],1),([limit+31],7),([],4)):
        x = dict(prices=values,discount=k)
        assert x not in checks and x not in [p[0] for p in train]
        rid = storage.submit(dict(task,case=x))
        events = automatic(rid)["events"]
        assert events[-1]["state"]=="COMPLETED"
        info = events[-2]["detail"]
        assert info["route"]=="L2"
        row["calls"] += info["model_calls"]
        actual = json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())["value"]
        row["outputs"].append([x,expected(x),actual])
    return dict(row,status="wrong" if any(y!=z for _,y,z in row["outputs"]) else "correct")


def probe(arm):
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from label_study import offline
    sys.addaudithook(offline)
    sys.path.insert(0,str(Path("axi.pyz").resolve()))
    from axi import model, transform
    model.Ollama.generate = lambda *a,**kw: sys.exit(97)
    assert str(transform.__file__).startswith(str(Path("axi.pyz").resolve()))
    for limit in random.Random(SEED).sample(range(201,100000),12)+[50000,2]:
        for rule in range(4):
            with TemporaryDirectory() as tmp,chdir(tmp):
                print("CAP_RESULT",json.dumps(trial(arm,limit,rule)),flush=True)


if __name__ == "__main__":
    assert sys.flags.optimize == 0
    if len(sys.argv)>1:
        probe(sys.argv[1])
    else:
        for arm,(name,checksum) in BUNDLES.items():
            source = ROOT/"packaging"/name
            assert hashlib.sha256(source.read_bytes()).hexdigest()==checksum
            with TemporaryDirectory() as tmp:
                with zipfile.ZipFile(source) as z:
                    for entry in ("axi.pyz","fixtures/cart.json"):
                        z.extract(entry,tmp)
                subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),arm],
                               cwd=tmp,check=True,timeout=240)

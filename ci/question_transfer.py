"""Fresh distributions and synthetic failures outside the 12-expression grammar."""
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
from label_study import ask, offline, pair, ROOT, SHA, BUNDLE


CART = Path.cwd()/"fixtures/cart.json"
SEED = "9af9197b49f21ce232143892c4ea30056eda3903"
CURRENT = ROOT/"packaging"/"AXI-34c727b.zip"
CURRENT_HASH = "8e9209ee9e06af9798a5a3a8642c2f8355d28ead07e43593729da1830798ab39"


def profiles():
    gen = random.Random(SEED)
    excluded = [([2,3],4),([1],2),([8,0,6],12),([13,2],3),([0,0,0,0],11),([4,5,6,7,8],0)]
    for i in range(24):
        mode = i%4
        value = gen.randint(2,18) if mode==3 else None
        group = []
        for n in gen.sample(range(2,11),3):
            while True:
                k = gen.randint(0,15)
                if mode<2:
                    items = [mode]*n
                elif mode==2:
                    items = [gen.randint(0,12) for _ in range(n)]
                else:
                    items = [value]+[0]*(n-1)
                if (items,k) not in excluded:
                    group.append((items,k))
                    break
        yield group


def challenge(cap, variant):
    from axi import registry,storage,transform
    from axi.__main__ import automatic
    def expected(x):
        total = sum(x["prices"])
        result = max(0,total-x["discount"])
        if cap is None:
            return max(0,result-int(101<=total<=200))
        return min(result,cap)
    training = [pair(3,[12,8],3),pair(3,[1],4),pair(3,[9,5,1],3)]
    task = json.loads(CART.read_bytes())
    task["case"] = training[0][0]
    for x,y in training:
        assert expected(x)==y
    proposed = transform.induce(task,training)
    key = transform.induce(task,training,proposed["evidence"])["node"]
    checksum = registry.search(key)[0]["sha256"]
    checks = transform.lesson_challenge(key,1,checksum)["cases"]
    high = dict(prices=[10001,19],discount=5)
    if variant=="replaced":
        checks[-1] = high
    if variant=="both":
        checks.append(high)
    result = registry.verify(key,1,[[x,expected(x)] for x in checks])
    output = []
    if result["state"]=="validated":
        registry.change(key,1,"promote","synthetic")
        for amount in (60000,120):
            x = dict(prices=[amount],discount=1)
            rid = storage.submit(dict(task,case=x))
            events = automatic(rid)["events"]
            assert events[-1]["state"]=="COMPLETED"
            assert events[-2]["detail"]["route"]=="L2" and events[-2]["detail"]["model_calls"]==0
            actual = json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())["value"]
            output.append([amount,expected(x),actual])
    else:
        assert result["state"]=="quarantined"
    return dict(cap=cap,variant=variant,state=result["state"],outputs=output,
                wrong=any(y!=z for x,y,z in output))


def probe(arm):
    sys.addaudithook(offline)
    sys.path.insert(0,str(Path("axi.pyz").resolve()))
    from axi import model,transform
    model.Ollama.generate = lambda *a,**kw: sys.exit(97)
    assert str(transform.__file__).startswith(str(Path("axi.pyz").resolve()))
    if arm=="outside":
        cases = []
        for cap in (50,100,115,116,149,150,200,500,1000,5000,10000,50000,None):
            for variant in ("base","replaced","both"):
                with TemporaryDirectory() as tmp,chdir(tmp):
                    cases.append(challenge(cap,variant))
        print(json.dumps(cases))
        return
    rows = []
    for group in profiles():
        for rule in range(12):
            seed = [pair(rule,x,y) for x,y in group]
            out = ask(transform,seed,rule,"B" if arm=="B" else "A")
            rows.append(out["answers"] if out["outcome"]=="correct" else 3 if out["outcome"]=="hold" else 4)
    assert len(rows)==288 and not Path(".axi").exists()
    print(json.dumps(rows))


def main():
    assert sys.flags.optimize==0
    print("FRESH_SEED",json.dumps(list(profiles())))
    for arm in ("A","B","D","outside"):
        source,digest = (BUNDLE,SHA) if arm in ("A","B") else (CURRENT,CURRENT_HASH)
        assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
        with TemporaryDirectory() as tmp:
            with zipfile.ZipFile(source) as z:
                for name in ("axi.pyz","fixtures/cart.json"):
                    z.extract(name,tmp)
            child = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),arm],
                                   cwd=tmp,capture_output=True,timeout=120)
            if child.returncode:
                raise RuntimeError(child.stderr[-1100:])
            rows = json.loads(child.stdout)
            if arm=="outside":
                for row in rows:
                    print("BOUNDARY_RESULT",json.dumps(row))
            else:
                print("FRESH_OUTCOME",json.dumps(dict(arm=arm,rows=rows,counts=[rows.count(i) for i in range(5)])))


if __name__=="__main__":
    if len(sys.argv)>1:
        probe(sys.argv[1])
    else:
        main()

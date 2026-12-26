"""Measure answer burden for the fixed public 12-program grammar, with a hard budget."""
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from contextlib import chdir
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT/"packaging"/"AXI-daffce3.zip"
SHA = "2acf86985eb48f37f3d03db63c16941579d4fba3c19ff2a7e4a4879bfce3bf3d"


def offline(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
        os._exit(98)


def label(rule, case):
    total = 0
    for x in case["prices"]:
        total += x if rule < 6 else 1
    value = case["discount"]
    diff = total-value
    return (total, total+value, diff, diff if diff > 0 else 0,
            total*value, value if total > value else total)[rule % 6]


def pair(rule, seq, number):
    case = dict(prices=seq, discount=number)
    return [case, label(rule, case)]


def spec(key, case):
    task = json.loads(Path("fixtures/cart.json").read_bytes())
    task["objective"] = task["requirements"][0]["text"] = "Synthetic arithmetic contract " + str(key)
    task["case"] = case
    return task


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def sequence(mode, n):
    return [[1]*n, [2]*n, [0]*n, list(range(1,n+1)), [1]*(n-1)+[0], [5]+[0]*(n-1)][mode]


def expression(rule):
    name = "sum(prices)" if rule<6 else "len(prices)"
    return (name,name+"+discount",name+"-discount","max(0,"+name+"-discount)",
            name+"*discount","min("+name+",discount)")[rule%6]


def ask(transform, seed, rule, arm):
    fixed = [dict(prices=[2,3],discount=4),dict(prices=[1],discount=2)]
    repeated = [dict(prices=[1]*8,discount=4),dict(prices=[1]*9,discount=5)]
    task = spec(rule,seed[0][0])
    given = seed.copy()
    questions = []
    result = transform.induce(task, given)
    initial = result.get("reason",result["status"])
    while result["status"]=="HOLD" and len(questions)<2:
        query = result.get("next_input")
        if arm=="C":
            query = repeated[len(questions)]
        if arm=="B" or (arm=="D" and not query and result["reason"]=="insufficient_examples"):
            query = next(x for x in fixed if x not in questions)
        if query is None:
            break
        assert query not in [x for x,y in given]
        questions.append(query)
        given.append([query,label(rule,query)])
        result = transform.induce(task,given)
    outcome = "hold"
    if result["status"]=="PROPOSED":
        actual = result["plan"]["expression"]
        tests = [pair(rule,x,n) for x,n in [([8,0,6],12),([13,2],3),([0,0,0,0],11),([4,5,6,7,8],0)]]
        assert not ({sha(x) for x,y in given}&{sha(x) for x,y in tests})
        program = transform.Program(actual)
        ok = all(program.run(x)==y for x,y in tests)
        outcome = "correct" if ok and actual==expression(rule) else "wrong"
    return dict(initial=initial,answers=len(questions),outcome=outcome,
                cost=len(questions) if outcome=="correct" else 2,
                final=result.get("reason",result["status"]),queries=questions)


def study(transform,arms):
    rows = []
    for mode in range(6):
        for rule in range(12):
            seed = [pair(rule,sequence(mode,n),k) for n,k in [(3,1),(4,2),(7,3)]]
            row = dict(mode=mode,rule=rule,seed=sha(seed))
            for arm in arms:
                row[arm] = ask(transform,seed,rule,arm)
            rows.append(row)
    return rows


def run(target,arms):
    sys.path.insert(0,str(target))
    from axi import model,transform
    assert str(transform.__file__).startswith(str(target))
    model.Ollama.generate = lambda *a,**kw: os._exit(97)
    rows = study(transform,arms)
    assert not Path(".axi").exists()
    for row in rows:
        print("LABEL_CASE",json.dumps(row,sort_keys=True),flush=True)
    for arm in arms:
        cases = [x[arm] for x in rows]
        correct = [sum(x["outcome"]=="correct" and x["answers"]<=n for x in cases) for n in range(3)]
        print("LABEL_TOTAL",json.dumps(dict(arm=arm,n=len(rows),correct=correct,
              wrong=sum(x["outcome"]=="wrong" for x in cases),hold=sum(x["outcome"]=="hold" for x in cases),
              answers=sum(x["answers"] for x in cases),cost=sum(x["cost"] for x in cases))),flush=True)


if __name__=="__main__":
    assert sys.flags.optimize == 0 and hashlib.sha256(BUNDLE.read_bytes()).hexdigest()==SHA
    with TemporaryDirectory() as folder, chdir(folder):
        with zipfile.ZipFile(BUNDLE) as z:
            for name in ("axi.pyz","fixtures/cart.json"):
                z.extract(name)
        sys.addaudithook(offline)
        run(Path("axi.pyz").resolve(),"ABCD")

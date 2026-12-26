"""Public fixed grammar test. Run only the pinned ZIP inside an isolated child."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_generation_slot import ROOT, unpack


DRIVER = """
import hashlib
import json
import os
from argparse import Namespace
from pathlib import Path
import sys


def offline(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system"):
        os._exit(92)


sys.addaudithook(offline)
sys.path.insert(0, sys.argv[1])
from axi import model, transform, registry, node, storage
from axi.__main__ import automatic
assert str(transform.__file__).startswith(sys.argv[1])
model.Ollama.generate = lambda *a, **k: os._exit(93)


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


def run(task, file, expected):
    hashes = []
    for path in (None, file):
        rid = storage.submit(task)
        result = automatic(rid) if not path else node.operate(Namespace(op="run", run_id=rid, file=path))
        events = result["events"]
        assert events[-1]["state"] == "COMPLETED"
        step = events[-2]["detail"]
        assert step["model_calls"] == 0 and step["route"] == ("AXNODE" if path else "L2")
        data = Path(".axi/workspaces",rid,"out/result.json").read_bytes()
        assert json.loads(data) == {"value": expected}
        hashes.append(hashlib.sha256(data).hexdigest())
    assert hashes[0] == hashes[1]
    return hashes[0]


rows = []
for rule in range(12):
    training = [pair(rule, [1]*n, k) for n,k in [(3,1),(4,2),(7,3)]]
    task = spec(rule, training[0][0])
    fixed = training + [pair(rule, [1]*n, k) for n,k in [(8,4),(9,5),(10,6)]]
    control = transform.induce(task, fixed)
    assert control["reason"] == "ambiguous_rule" and "plan" not in control
    queries = []
    result = transform.induce(task, training)
    assert result["reason"] == "ambiguous_rule"
    while result["status"] == "HOLD" and len(queries) < 3:
        assert result["reason"] == "ambiguous_rule" and "plan" not in result
        query = result["next_input"]
        assert set(query) == {"prices","discount"} and query not in [x for x,y in training]
        queries.append([result["matches"],query])
        training.append([query,label(rule,query)])
        result = transform.induce(task, training)
    assert result["status"] == "PROPOSED"
    draft = transform.induce(task, training, result["evidence"])
    assert draft["status"] == "DRAFT"
    key = draft["node"]
    validation = [pair(rule, a,b) for a,b in [([5,2],8),([0,9,1],2),([11],5),([6,7,8,9],1)]]
    holdout = [pair(rule, a,b) for a,b in [([8,0,6],12),([13,2],3),([0,0,0,0],11),([4,5,6,7,8],0)]]
    assert len({sha(x) for x,y in training+validation+holdout}) == len(training)+8
    assert registry.verify(key,1,validation)["state"] == "validated"
    registry.change(key,1,"promote","synthetic")
    path = Path(node.write_package(key)["file"])
    outputs = [run(spec(rule,x),path,y) for x,y in holdout]
    rows.append(dict(rule=rule, expression=result["plan"]["expression"], control=control["matches"],
                     queries=queries, train=sha(training), validation=sha(validation), holdout=sha(holdout),
                     outputs=outputs, model_calls=0))

assert len({r["expression"] for r in rows}) == 12
small = [pair(0,[5,8],1),pair(0,[11],2),pair(0,[3,9,4],3)]
task = spec("cap",small[0][0])
proposal = transform.induce(task, small)
assert proposal["plan"]["expression"] == "sum(prices)"
key = transform.induce(task,small,proposal["evidence"])["node"]
checks = [pair(0,[5,2],8),pair(0,[0,9,1],2),[dict(prices=[80,60],discount=1),100]]
assert registry.verify(key,1,checks)["state"] == "quarantined"
for fn in (lambda: registry.change(key,1,"promote","synthetic"), lambda: node.write_package(key)):
    try:
        fn()
    except ValueError:
        continue
    raise AssertionError("hidden cap escaped")
print(json.dumps(rows))
"""


class RuleFamily(unittest.TestCase):
    def test_label_effort_and_transfer(self):
        self.exercise("AXI-85bb56c.zip","603b652f0f6daa2f7a1656ee9f8daf84aa6020d114b14ffb7d629cd51b7d6d6a")

    def test_fixed_rule_transfer(self):
        self.exercise("AXI-42ddbe3.zip","b291a6bf6b5285ec73df3aecaa9982a900d2dd59e0a0196a2cb89b55b8d400fb")

    def exercise(self,name,digest):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/"rules"
            target = unpack(self,root,name,digest)
            proc = subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,str(target)],
                                  cwd=root, capture_output=True,timeout=120)
            self.assertEqual(proc.returncode,0,proc.stderr[-900:])
            rows = json.loads(proc.stdout)
            self.assertEqual(len(rows),12)
            for row in rows:
                print("RULE_FAMILY",json.dumps(dict(row, archive=name)),flush=True)
            print("CAP_QUARANTINE",json.dumps({"promote":False,"export":False}),flush=True)

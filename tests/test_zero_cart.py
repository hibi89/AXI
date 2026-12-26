"""Compare approved local expressions with their packaged form, without model access."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER


PROBE = DRIVER.split("runpy.run_path")[0] + r"""
from argparse import Namespace
from contextlib import chdir
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib, json, shutil, time
from pathlib import Path
sys.path.insert(0, os.path.abspath("axi.pyz"))
from axi import model, node, registry, storage, transform
from axi.__main__ import automatic

def no_model(*a, **kw):
    raise AssertionError("model path entered")

model.Ollama.generate = no_model
home = Path.cwd()
away = home.parent/"복원 위치"
away.mkdir()
def fixture(name):
    return json.loads(Path("fixtures", name+".json").read_bytes())

task = fixture("cart")
initial = fixture("cart-expression")
checks = fixture("cart-validation")
cost = {}
rows = []

def timed(label, fn, *args, **kwargs):
    start = time.perf_counter_ns()
    value = fn(*args, **kwargs)
    cost[label] = time.perf_counter_ns()-start
    return value

def issue(plan):
    seed = storage.submit(task)
    out = storage.execute(seed, lambda t: transform.run(t, supplied=plan))
    assert out["events"][-1]["state"] == "COMPLETED"
    return seed

def promote(version, plan):
    prefix = "v"+str(version)+"_"
    seed = timed(prefix+"seed", issue, plan)
    body = timed(prefix+"draft", registry.extract, seed)
    key = body["node"]
    assert body["version"] == version
    assert timed(prefix+"verify", registry.verify, key, version, checks)["state"] == "validated"
    timed(prefix+"approve", registry.change, key, version, "promote", "synthetic")
    path = Path(timed(prefix+"export", node.write_package, key)["file"])
    assert node.preflight(path)["status"] == "MATCH"
    return key, path

def args(path, run):
    return Namespace(op="run", file=path, run_id=run)

def attempt(t, expected, route, path=None):
    start = time.perf_counter_ns()
    run = storage.submit(t)
    answer = automatic(run) if path is None else node.operate(args(path, run))
    events = answer["events"]
    assert events[-1]["state"] == "COMPLETED"
    detail = events[-2]["detail"]
    assert (detail["route"], detail["model_calls"]) == (route, 0)
    result = Path(".axi/workspaces", run, "out/result.json").read_bytes()
    assert json.loads(result) == {"value": expected}
    sha = hashlib.sha256(result).hexdigest()
    assert events[-1]["detail"]["artifact"] == sha
    assert Path(".axi/objects", sha).read_bytes() == result
    elapsed = time.perf_counter_ns()-start
    assert elapsed < 10_000_000_000
    return run, sha, elapsed

def blocked(t, path):
    run = storage.submit(t)
    try:
        node.operate(args(path, run))
    except PermissionError:
        pass
    events = storage.report(run)["events"]
    assert events[-1]["state"] == "HOLD", events[-1]
    assert not Path(".axi/workspaces", run, "out/result.json").exists()
    assert "artifact" not in events[-1]["detail"]
    return events[-1]["detail"]["reason"]

key, path = promote(1, initial)
snap = timed("snapshot", storage.snapshot_create)
timed("copy", shutil.copytree, home/snap["folder"], away/"backup")
with chdir(away):
    restored = timed("restore", storage.snapshot_check, Path("backup"), snap["evidence"], snap["authority"],
                     restore=True)
    assert restored["status"] == "BOUND" and restored["authority"] != snap["authority"]
    assert node.preflight(path)["status"] == "MATCH"

for i in range(1, 13):
    price, qty, extra, discount = 17+i, 1+i%3, 3*i, i*i+2
    expected = price*qty + extra*2 - discount
    if expected < 0:
        expected = 0
    t = deepcopy(task)
    t["case"] = dict(prices=[price]*qty+[extra,extra], discount=discount)
    assert t["case"] != task["case"] and all(t["case"] != x[0] for x in checks)
    labels = ["local", "packed", "moved"]
    row = dict(i=i, expected=expected, order=labels[(i-1)%3:]+labels[:(i-1)%3], ns={})
    outputs = set()
    for label in row["order"]:
        with chdir(away if label == "moved" else home):
            run, sha, elapsed = (attempt(t, expected, "L2") if label == "local"
                                 else attempt(t, expected, "AXNODE", path))
            outputs.add(sha)
            row["ns"][label] = elapsed
            if label == "local":
                review = run
    assert len(outputs) == 1
    row["artifact"] = outputs.pop()
    rows.append(row)

transform.review_result(review, {"value": expected}, (datetime.now(timezone.utc).date()+timedelta(days=1)).isoformat())
_, _, cache = attempt(t, expected, "L0")
holds = {}
for label, rule in (("discount", "Use a percentage discount."),
                    ("tax", "Add ten percent sales tax."),
                    ("currency", "Convert to a second currency.")):
    changed = deepcopy(t)
    changed["objective"] += " "+rule
    changed["requirements"][0]["text"] = changed["objective"]
    holds[label] = blocked(changed, path)
changed = deepcopy(t)
changed["case"]["discount"] = str(discount)
holds["schema"] = blocked(changed, path)
side = Path(str(path)+".axi.json")
saved = side.read_bytes()
side.write_bytes(b"{}")
assert node.preflight(path)["status"] == "HOLD"
side.write_bytes(saved)
assert node.preflight(path)["status"] == "MATCH"
key2, next_path = promote(2, {"expression":"max(sum(prices)-discount, 0)"})
assert key2 == key
assert node.preflight(path)["status"] == "HOLD"
attempt(t, expected, "AXNODE", next_path)
registry.change(key, 1, "rollback", "synthetic")
assert node.preflight(next_path)["status"] == "HOLD"
attempt(t, expected, "AXNODE", path)
registry.change(key, 1, "revoke", "synthetic")
assert node.preflight(path)["status"] == "HOLD"
holds["revoked"] = blocked(t, path)
print(json.dumps(dict(cost=cost, rows=rows, cache_ns=cache, holds=holds, model_calls=0,
                      damaged=True, switched=True, rollback=True, restored=True)))
"""


class OfflineReuse(unittest.TestCase):
    def test_cart_transfer(self):
        artifact = Path(__file__).resolve().parents[1]/"packaging"/"AXI-2a1d8fc.zip"
        self.assertEqual(hashlib.sha256(artifact.read_bytes()).hexdigest(),
                         "61663bd9ffafb26c72197f38fdf4e98fe6d4376ccd6f0ca85fd9f29b1855762e")
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)/"원본"
            with zipfile.ZipFile(artifact) as z:
                for name, digest in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), digest)
                z.extractall(home)
            proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", PROBE],
                                  cwd=home, capture_output=True, timeout=120)
            self.assertEqual(proc.returncode, 0, proc.stderr[-1100:])
            record = json.loads(proc.stdout)
            self.assertEqual(len(record["rows"]), 12)
            print("ZERO_CART", json.dumps(record), flush=True)

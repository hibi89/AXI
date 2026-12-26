"""Synthetic clock for attribution, not a speed comparison."""
from contextlib import chdir
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_generation_slot import ROOT, unpack
from test_induction import EXAMPLES


CLOCK = """
import json, sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from axi import transform, registry
task, examples, checks = json.load(sys.stdin)
proposal = transform.induce(task, examples)
original = transform.run
now = 0
def tick():
    global now
    now += 100
    return now
def delayed(*args, **kwargs):
    global now
    now += 1000000000
    return original(*args, **kwargs)
time.perf_counter_ns = tick
registry.perf_counter_ns = tick
transform.run = delayed
start = tick()
draft = transform.induce(task, examples, proposal["evidence"])
key = draft["node"]
registry.verify(key, 1, checks)
registry.change(key, 1, "promote", "synthetic")
wall = tick()-start
costs = registry.details(key, 1)["costs"]
life = costs["lifecycle"]
print(json.dumps(dict(elapsed=wall, first=life["first_activation_ns"],
                      accounted=life["accounted_ns"], source=costs["source"]["attempt_ns"])))
"""


def trial(test, archive=None):
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        old = unpack(test, base/"baseline", "AXI-87e56d0.zip",
                     "22f1a30a6040967ba192bd9c7bff52946ecf33a1820817b83a8bbe9e583f6179")
        new = unpack(test, base/"candidate", *archive) if archive else ROOT/"src"
        data = [(ROOT/"fixtures"/name).read_bytes() for name in ("cart.json","cart-validation.json")]
        payload = json.dumps([json.loads(data[0]), EXAMPLES, json.loads(data[1])]).encode()
        metrics = {}
        for key, target in (("old", old), ("new", new)):
            folder = base/key
            folder.mkdir()
            proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", CLOCK, str(target)],
                                  cwd=folder, input=payload, capture_output=True, timeout=45)
            test.assertEqual(proc.returncode, 0, proc.stderr[-500:])
            item = metrics[key] = json.loads(proc.stdout)
            test.assertGreaterEqual(item["source"], 10**9)
            test.assertEqual(item["first"], item["accounted"])
            test.assertGreaterEqual(item["accounted"], item["source"])
            test.assertLess(item["elapsed"], 2*10**9)
        test.assertGreater(metrics["old"]["accounted"], metrics["old"]["elapsed"])
        test.assertLessEqual(metrics["new"]["accounted"], metrics["new"]["elapsed"])
        print("INDUCE_CLOCK", json.dumps(dict(archive=bool(archive), **metrics)), flush=True)


class ExampleReview(unittest.TestCase):
    def test_clock(self):
        trial(self)

    def test_followup(self):
        from axi.transform import induce
        task = json.loads((ROOT/"fixtures/cart.json").read_bytes())
        ambiguous = [EXAMPLES[0], EXAMPLES[2], [dict(prices=[2,4], discount=2),4]]
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
            ask = induce(task, ambiguous)
            self.assertEqual((ask["status"], ask["reason"], ask["matches"]), ("HOLD","ambiguous_rule",2))
            example = ask["next_input"]
            self.assertNotIn(example, [x for x,y in ambiguous])
            self.assertNotIn("plan", ask)
            diff = sum(example["prices"])-example["discount"]
            self.assertLess(diff, 0)
            for answer, expected in ((diff,"sum(prices)-discount"), (0,"max(0,sum(prices)-discount)")):
                result = induce(task, ambiguous+[[example, answer]])
                self.assertEqual(result["plan"]["expression"], expected)
            self.assertFalse(Path(".axi").exists())

    def test_updated_clock(self):
        trial(self, ("AXI-7f1c6e3.zip", "355361a4fbab25858a9f5f5f55865f3d0cad5088768b778ba42f503bfac61308"))

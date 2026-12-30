"""AX ZERO rule search. Compare observation strategies without writing a draft."""
from pathlib import Path
import json
import random
from axi import transform
from axi.expression import Program
from axi.task import digest
from itertools import product

BASE = Path(__file__).resolve().parents[1]
INITIAL = [dict(items=[1],offset=0),dict(items=[1,1],offset=0),dict(items=[1,1,1],offset=0)]
POOL = [dict(items=list(items),offset=o) for items,o in product(
    ((),(0,),(1,),(2,3),(0,2,0),(1,1,1),(3,1,2),(8,),(15,),(2,2,3,5)),(0,1,2,4,7,13))]


def task(case):
    t = json.loads((BASE/"fixtures/settlement.json").read_bytes())
    t.update(family=transform.FAMILY,evaluator_version=transform.EVALUATOR,case=case,
             objective="infer the reviewed numeric rule")
    t["requirements"][0].update(text=t["objective"],acceptance_ref=transform.EVALUATOR)
    return t


def truth(rule,x):
    data,n = x["items"],x["offset"]
    total = sum(data)
    if rule<12:
        v = total if rule<6 else len(data)
        return [v,v+n,v-n,max(0,v-n),v*n,min(v,n)][rule%6]
    return [min(total,6),min(total,11),sum(set(data)),sum(data[:3]),
            (total+n if total<7 else total),max(1,total-n),
            sum(data)+int(0 in data),len([z for z in data if z>0]),
            total-(n if n>1 else 0),total+int(not data)][rule-12]


def evaluate(strategy,rule,seed):
    observations = INITIAL.copy()
    rng = random.Random(seed)
    pending = [x for x in POOL if x not in observations]
    rng.shuffle(pending)
    while True:
        pairs = [[x,truth(rule,x)] for x in observations]
        candidate = transform.induce(task(observations[0]),pairs)
        probe = strategy(candidate,observations,pending)
        if probe is None or len(observations)>=8:
            break
        assert probe not in observations
        observations.append(probe)
        if probe in pending:
            pending.remove(probe)
    # Validation is outside the observation pool and never drives selection.
    tests = [dict(items=list(items),offset=o) for items,o in product(
        ((17,), (0,0,7), (2,3,2,4,1), (1,2,3,4), (9,0,2),()),(1,5,12,21))]
    tests = [x for x in tests if x not in POOL and x not in observations]
    if candidate["status"]=="PROPOSED":
        program = Program(candidate["plan"]["expression"])
        wrong = sum(program.run(x)!=truth(rule,x) for x in tests)
        status = "WRONG" if wrong else "MATCH"
    else:
        status = "HOLD"
    return status,len(observations)


def pick_random(c,seen,pending):
    return pending[0] if c.get("next_input") is not None else None


def pick_active(c,seen,pending):
    return c.get("next_input")


def compare(name,method,seeds):
    counts = {}
    false = []
    for seed in seeds:
        for rule in range(22):
            status,n = evaluate(method,rule,seed)
            key = ("known_" if rule<12 else "outside_")+status
            counts[key] = counts.get(key,0)+1
            counts["observations"] = counts.get("observations",0)+n
            if status=="WRONG":
                false.append(rule)
    print("LAB_RESULT "+json.dumps(dict(method=name,tested=22*len(seeds),missed=len(false),
          wrong_rules=sorted(set(false)),counts=counts),sort_keys=True))


def run():
    for name,method in [("random",pick_random),("active",pick_active)]:
        compare(name,method,range(4))

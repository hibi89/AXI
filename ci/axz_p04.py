"""Counterexample search over a small settlement fault model, no model or network."""
from itertools import combinations
import json
import random
from axi.lesson_bridge import infer_identity
from axi_probe_night_1230 import suites, POLICIES

FAULTS = ("zero", "negative", "absolute", "last", "gap", "adjacent",
          "duplicate", "refund_duplicate", "zero_conflict", "cross_equal", "cross_diff")
HOLD = ("HOLD", None, None)


def settle(rows, policy, faults=()):
    groups = {}
    previous = None
    for i,(vendor, receipt, cents) in enumerate(rows):
        if (not cents and "zero" in faults) or (cents < 0 and "negative" in faults):
            continue
        if "absolute" in faults:
            cents = abs(cents)
        split = policy == "vendor_receipt"
        for v,r,c in rows:
            if v != vendor and r == receipt and ("cross_equal" if c == cents else "cross_diff") in faults:
                split = not split
                break
        key = (vendor if split else "", receipt)
        if key in groups:
            if groups[key] != cents:
                if ("last" in faults or ("gap" in faults and previous != key)
                        or ("adjacent" in faults and previous == key)
                        or ("zero_conflict" in faults and 0 in (groups[key], cents))):
                    groups[key] = cents
                else:
                    return HOLD
            elif "duplicate" in faults or ("refund_duplicate" in faults and cents < 0):
                groups[("extra", i)] = cents
        else:
            groups[key] = cents
        previous = key
    return ("OK", sum(groups.values()), len(groups))


def pool(seed, size):
    rng = random.Random(seed)
    for _ in range(size):
        n = rng.randint(5, 500) + (1000 if seed == 4201 else 0)
        a = ["a","r",rng.choice([0,n,-n])]
        b = [rng.choice(["a","b"]),"r",rng.choice([0,n,-n,a[2]])]
        rows = [a,b,["c","q",rng.choice([0,n,-n])]]
        if rng.randrange(2):
            rows.append(a)
        rng.shuffle(rows)
        yield rows


def observed(probes, policy, faults):
    records = []
    for rows in probes:
        status,total,count = settle(rows, policy, faults)
        records.append(dict(rows=[dict(vendor=v,receipt=r,cents=c) for v,r,c in rows],
                            observed=dict(status=status,total_cents=total,count=count)))
    return infer_identity(records)


def train():
    # Select only against single faults and never consult held-out pairs.
    inputs = list(pool(4101,256))
    targets = {(policy,f) for policy in POLICIES for f in FAULTS}
    coverage = [{(p,f) for p,f in targets if settle(rows,p,(f,)) != settle(rows,p)}
                for rows in inputs]
    chosen = []
    while targets and len(chosen)<8:
        idx = max(range(len(inputs)), key=lambda i:(len(coverage[i] & targets),-len(inputs[i])))
        if not coverage[idx] & targets:
            break
        targets -= coverage[idx]
        chosen.append(inputs[idx])
    return chosen


def run():
    held = list(pool(4201,512))
    original = set(map(str,pool(4101,256)))
    held = [r for r in held if str(r) not in original]
    assert len(held) >= 400
    methods = suites(17)
    methods["greedy"] = train()
    for name in ("full","triple","greedy"):
        probes = methods[name]
        misses, equiv, examples = [], [], []
        for policy in POLICIES:
            valid = observed(probes,policy,())
            assert valid["status"] == "DRAFT" and valid["identity"] == policy
            for faults in combinations(FAULTS,2):
                witness = next((r for r in held if settle(r,policy,faults)!=settle(r,policy)),None)
                if witness is None:
                    equiv.append([policy,*faults])
                    continue
                decision = observed(probes,policy,faults)
                if decision["status"] != "HOLD":
                    misses.append([policy,*faults])
                    if len(examples)<2:
                        examples.append([policy,faults,witness,settle(witness,policy),
                                         settle(witness,policy,faults),decision["status"]])
        print("LAB_RESULT "+json.dumps(dict(method=name,probes=probes,excluded=equiv,
              tested=len(POLICIES)*55-len(equiv),missed=len(misses),misses=misses,
              examples=examples),sort_keys=True))

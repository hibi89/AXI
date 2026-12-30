"""Check reference-call budgets for repeated requests in a fixed domain."""
from collections import OrderedDict
from time import perf_counter_ns
from itertools import cycle,islice
import json
import random
from axz_p38 import domain,inside,check,lookup
from statistics import median
from axi.expression import Program


def feed(mode,n):
    rng = random.Random(1938)
    values = list(domain())
    rng.shuffle(values)
    if mode=="hot":
        values = values[:32]
    if mode=="mixed":
        return [rng.choice(values[:64] if rng.randrange(10)<9 else values) for _ in range(n)]
    return list(islice(cycle(values),n))


def test(mode,sequence):
    start = perf_counter_ns()
    calls = 0
    cache = OrderedDict()
    def reference(x):
        nonlocal calls
        calls += 1
        return max(0,sum(x["items"])-x["offset"])
    candidate = "max(0,sum(items)-offset)"
    verified = check(reference,candidate)[0] if mode=="full" else None
    total = 0
    outputs = []
    for x in sequence:
        if not inside(x):
            raise ValueError("outside domain")
        if mode=="direct":
            value = reference(x)
        elif mode=="full":
            value = verified.run(x)
        else:
            key = (tuple(x["items"]),x["offset"])
            if key not in cache:
                cache[key] = reference(x)
                if len(cache)>256:
                    cache.popitem(last=False)
            else:
                cache.move_to_end(key)
            value = cache[key]
        outputs.append(value)
    elapsed = (perf_counter_ns()-start)//1000
    assert outputs==[max(0,sum(x["items"])-x["offset"]) for x in sequence]
    return [calls,elapsed]


def run():
    modes = ("direct","lru","full")
    for family in ("hot","mixed","sweep"):
        seq = feed(family,16384)
        trials = {mode:[] for mode in modes}
        for i in range(6):
            order = modes[i%3:]+modes[:i%3]
            for mode in (order if i<3 else order[::-1]):
                trials[mode].append(test(mode,seq))
        times = {m:median(e[1] for e in runs) for m,runs in trials.items()}
        wins = sum(b[1]<a[1] for a,b in zip(trials["direct"],trials["lru"]))
        print("LAB_RESULT "+json.dumps(dict(method=family,tested=len(seq),missed=0,
              median_us=times,cache_wins=wins,trials=trials),sort_keys=True))

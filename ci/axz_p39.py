"""Check reference-call budgets for repeated requests in a fixed domain."""
from collections import OrderedDict
from time import perf_counter_ns
from itertools import cycle,islice
import json
import random
from axz_p38 import domain,inside,check,lookup
from axz_p36 import truth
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
        return truth(3,x)
    candidate = "max(0,sum(items)-offset)"
    verified = check(reference,candidate)[0] if mode=="full" else None
    total = 0
    outputs = []
    for x in sequence:
        assert inside(x)
        if mode=="direct":
            value = reference(x)
        elif mode=="full":
            state,value = lookup(verified,x)
            assert state=="CHECKED"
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
    for family in ("hot","mixed","sweep"):
        for n in (128,4096,16384):
            seq = feed(family,n)
            cost = {mode:test(mode,seq) for mode in ("direct","lru","full")}
            assert cost["full"][0]==4686 and cost["direct"][0]==n
            print("LAB_RESULT "+json.dumps(dict(method=family+str(n),tested=n,missed=0,
                  calls_us=cost,distinct=len({(tuple(x["items"]),x["offset"]) for x in seq})),sort_keys=True))

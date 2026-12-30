"""Exhaustive equivalence on an explicit finite product, never outside it."""
from itertools import product
import json
from time import perf_counter_ns
from axi.expression import Program
from axi import transform
from axi.task import digest
from axz_p36 import INITIAL,task,truth
from axz_p37 import first,extra

ALPHABET = (0,1,2,8,23)
OFFSETS = (0,1,2,7,13,16)
MAXLEN = 4


def domain():
    for length in range(MAXLEN+1):
        for xs in product(ALPHABET,repeat=length):
            for n in OFFSETS:
                yield dict(items=list(xs),offset=n)


def inside(x):
    return (type(x) is dict and set(x)=={"items","offset"} and type(x["items"]) is list
            and len(x["items"])<=MAXLEN and type(x["offset"]) is int and x["offset"] in OFFSETS
            and all(type(v) is int and v in ALPHABET for v in x["items"]))


def evaluate(fn):
    seen = INITIAL.copy()
    while True:
        c = transform.induce(task(seen[0]),[[x,fn(x)] for x in seen])
        if len(seen)>=8:
            break
        probe = first(c,seen,[])
        if probe is None:
            break
        seen.append(probe)
    if c["status"]!="PROPOSED":
        return None
    return c["plan"]["expression"]


def check(fn,expression):
    program = Program(expression)
    for i,x in enumerate(domain(),1):
        if program.run(x)!=fn(x):
            return None,i
    return program,i


def lookup(verified,x):
    if verified is None or not inside(x):
        return "HOLD",None
    return "CHECKED",verified.run(x)


def run():
    total = sum(1 for _ in domain())
    assert total==4686
    boundary = [dict(items=a,offset=b) for a,b in [([1]*6,0),([1,3],0),([1],9),([False],0),
                ([],False),([-1],1),([1.0],1),([8]*5,13),([],25)]]
    for group,count in (("known",12),("outside",10),("extra",8)):
        start = perf_counter_ns()
        matched,failed,held,calls,errors = [],[],[],0,0
        for i in range(count):
            def fn(x):
                return extra(i,x) if group=="extra" else truth(i+(12 if group=="outside" else 0),x)
            expression = evaluate(fn)
            if expression is None:
                held.append(i)
                continue
            verified,n = check(fn,expression)
            calls += n
            assert all(lookup(verified,x)==("HOLD",None) for x in boundary)
            if verified is None:
                failed.append(i)
            else:
                matched.append(i)
                assert n==total
                for x in domain():
                    errors += int(lookup(verified,x)!=("CHECKED",fn(x)))
        assert not errors and (group!="known" or len(matched)==12)
        print("LAB_RESULT "+json.dumps(dict(method=group,tested=count,missed=errors,
              matched=matched,rejected=failed,held=held,checks=calls,scope=total,
              elapsed_ms=(perf_counter_ns()-start)//1000000),sort_keys=True),flush=True)

"""Challenge unique candidates before review. Never approve during scoring."""
import json
from itertools import product
from axi import transform
from axi.expression import Program
from axz_p36 import evaluate, compare, pick_active, truth, INITIAL, task

GUARDS = [dict(items=[],offset=1),dict(items=[0,2,3,15],offset=1),
          dict(items=[2,2],offset=13)]


def guarded(c,seen,pending):
    if c["status"]=="PROPOSED":
        return next((x for x in GUARDS if x not in seen),None)
    return pick_active(c,seen,pending)


def first(c,seen,pending):
    if c.get("reason")=="no_matching_rule":
        return None
    return next((x for x in GUARDS if x not in seen),None) or pick_active(c,seen,pending)


def extra(rule,x):
    a,n = x["items"],x["offset"]
    s = sum(a)
    return [min(40,s),s+int(len(a)>5),s+int(n>15),s+int(a==sorted(a,reverse=True) and len(a)>1),
            len(a)+int(8 in a),s+int(any(v>20 for v in a)),s+int(len(set(a))==2),
            s+int(n==0 and len(a)==0)][rule]


def extended(method):
    # New functions not used to select the fixed three probes.
    checks = [dict(items=list(a),offset=n) for a,n in product(
          ((),(9,8),(2,3,2),(22,27),tuple(range(8))), (0,3,16,25))]
    result = []
    for rule in range(8):
        seen = INITIAL.copy()
        while True:
            c = transform.induce(task(seen[0]),[[x,extra(rule,x)] for x in seen])
            probe = method(c,seen,[])
            if probe is None or len(seen)>=8:
                break
            assert probe not in seen
            seen.append(probe)
        if c["status"]=="PROPOSED":
            program = Program(c["plan"]["expression"])
            if any(program.run(x)!=extra(rule,x) for x in checks if x not in seen):
                result.append(rule)
    return result


def run():
    for name,method in [("after",guarded),("first",first)]:
        compare(name,method,range(1))
        wrong = extended(method)
        print("LAB_RESULT "+json.dumps(dict(method=name+"_new",tested=8,missed=len(wrong),
              wrong_rules=wrong),sort_keys=True))

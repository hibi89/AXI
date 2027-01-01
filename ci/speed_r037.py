"""R037. Learn only from simulated small examples, then freeze predictions before grading."""
from pathlib import Path
import os,sys,random,time
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero import answer,parse_question,verify_answer
from axi.zero_induce import discover
from axi.zero_lab import compile_trial,micro_world
from axi.zero_counts import small_counts
from axi.task import canonical,digest
from zero_domains34 import TEMPLATES as MATERIALS,rows as material_rows
from zero_domains35 import TEMPLATES as COUNTS,rows as count_rows
from speed_r008 import emit


def batch(name):
    rng=random.Random("R037-quantity-"+name)
    old=(material_rows if name in MATERIALS else count_rows)(name)
    n=len(old[0])
    tests=[]
    for _ in range(20000):
        if name in MATERIALS:
            # One material outside all previous sampling ranges, and both low
            # and high inventories of its partners. Tiny domains never overlap.
            row=[rng.randint(0,36) for _ in range(n)]
            row[rng.randrange(n)]=rng.randint(34,44)
            row=tuple(row)
        elif name in ("both","either","exclusive"):
            row=(rng.randint(1,45),rng.randint(1,45),rng.randint(321,735))
        elif name=="cycles":
            b=rng.randint(1,60)
            row=(rng.randint(221,680),b,rng.randrange(b))
        elif name=="extra":
            row=(rng.randint(261,780),rng.randint(1,53),rng.randint(0,20))
        else:
            row=(rng.randint(261,780),rng.randint(1,57))
        if row not in old and row not in tests:
            tests.append(row)
        if len(tests)==64:
            return tests
    raise RuntimeError("sampling")


def main():
    assert __debug__
    out={}
    for name,template in {**MATERIALS,**COUNTS}.items():
        original=(material_rows if name in MATERIALS else count_rows)(name)[0]
        plan,stock,_=parse_question(template.format(*original))
        checked=small_counts(plan) if name in COUNTS else micro_world(plan)
        t=time.perf_counter()
        learned=discover(checked,compile_trial)
        elapsed=round((time.perf_counter()-t)*1000,3)
        candidate=compile_trial(learned["formula"],len(original)) if learned["formula"] else None
        items=batch(name)
        assert not set(items)&{x for x,_ in checked or []}
        results=dict(induced=[],guard=[],certified=[])
        for x in items:
            try:
                trial=candidate(x) if candidate else None
            except (ValueError,KeyError,ArithmeticError,TypeError):
                trial=None
            results["induced"].append(trial)
            q=template.format(*x)
            cert=answer(q)
            assert verify_answer(q,cert)
            results["guard"].append(trial if trial==cert["value"] else None)
            results["certified"].append(cert["value"])
        out[name]=dict(learned=learned,simulation=digest(checked),inputs=digest(items),values=results)
        emit("learn",name=name,ms=elapsed,**out[name])
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r037.json"
    with path.open("xb") as f:
        f.write(canonical(out).encode())
    emit("frozen",os=sys.platform,sha=digest(out),tasks=len(out))
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
        f.write("fingerprint="+digest(out)+"\n")


if __name__=="__main__":
    main()

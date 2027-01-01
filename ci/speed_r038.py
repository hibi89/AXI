"""Reproduce R037 on frozen inputs then stress a fresh transfer split."""
from pathlib import Path
import os,sys,random,time
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero import answer,parse_question,verify_answer
from axi.zero_induce import discover
from axi.zero_lab import compile_trial,micro_world
from axi.zero_active import membership,recover,predict
from axi.task import canonical,digest
from speed_r037 import batch as old_batch,MATERIALS,material_rows
from speed_r008 import emit


def batch(name):
    rng=random.Random("independent-boundary-38-"+name)
    n=len(material_rows(name)[0])
    out=[]
    while len(out)<64:
        v=[rng.randint(0,37) for _ in range(n)]
        v[rng.randrange(n)]=rng.randint(45,68)
        if tuple(v) not in out:
            out.append(tuple(v))
    return out


def main():
    assert __debug__
    out={}
    for name,template in MATERIALS.items():
        original=material_rows(name)[0]
        plan,stock,_=parse_question(template.format(*original))
        checked=micro_world(plan)
        old=discover(checked,compile_trial)
        trial=compile_trial(old["formula"],len(original)) if old["formula"] else None
        # Freeze learning before asking for any test input.
        probe=membership(plan)
        t=time.perf_counter()
        model=recover(len(original),probe)
        elapsed=round((time.perf_counter()-t)*1000,3)
        if model and any(predict(model,x)!=v for x,v in checked):
            model=None
        first=old_batch(name)
        fresh=batch(name)
        assert len(set(first+fresh))==128 and min(max(x) for x in fresh)>=45
        values={}
        for group,items in [("old",first),("fresh",fresh)]:
            rows=dict(induced=[],active=[],checked=[])
            for x in items:
                try:
                    direct=trial(x) if trial else None
                except (ValueError,TypeError,ArithmeticError):
                    direct=None
                rows["induced"].append(direct)
                v=predict(model,x) if model else None
                rows["active"].append(v)
                question=template.format(*x)
                exact=answer(question)
                assert verify_answer(question,exact)
                rows["checked"].append(v if v==exact["value"] else None)
            values[group]=dict(inputs=digest(items),outputs=rows)
        out[name]=dict(program=model,baseline=old,values=values)
        emit("learn",name=name,ms=elapsed,**out[name])
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r038.json"
    with path.open("xb") as f:
        f.write(canonical(out).encode())
    emit("frozen",os=sys.platform,sha=digest(out),tasks=len(out))
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
        f.write("fingerprint="+digest(out)+"\n")


if __name__=="__main__":
    main()

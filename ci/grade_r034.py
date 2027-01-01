"""Independent reference and joint-counterexample validity after the API output is frozen."""
import sys,os
from pathlib import Path
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.task import parse,digest
from axi.expression import Program
from zero_domains34 import TEMPLATES,rows
from speed_r008 import emit
from grade_r032 import COSTS as PREVIOUS
COSTS={
    **PREVIOUS,
    "audio":[(5,2)],
    "survey":[(3,1),(2,2)],
    "fixture":[(i,3-i+j,2-j) for i in range(3) for j in range(3)],
    "studio":[(2,3,0),(3,0,2)],
    "학습":[(3,2,1)],
    "모둠":[(1+i,1+j,3-i-j) for i in range(3) for j in range(3-i)],
    "영상":[(2,3),(4,1)],
    "직물":[(i,2-i+j,3-j+k,3-k) for i in range(3) for j in range(4) for k in range(2)],

}


@lru_cache(None)
def optimum(name,x):
    value=0
    for recipe in COSTS[name]:
        rest=tuple(a-b for a,b in zip(x,recipe,strict=True))
        if min(rest)>=0:
            value=max(value,1+optimum(name,rest))
    return value


def main():
    assert __debug__
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r034.json"
    data=parse(path.read_bytes())
    assert digest(data)==sys.argv[1] and set(data)==set(COSTS)==set(TEMPLATES)
    for name in TEMPLATES:
        entry=data[name]
        example,*batch=rows(name)
        assert len(batch)==64 and example not in batch and digest(batch)==entry["hashes"]
        assert min(min(x) for x in batch)>=13
        answers=[optimum(name,x) for x in batch]
        assert len(set(answers))>=2
        codes={key:"".join("H" if guess is None else "C" if guess==v else "W"
                       for guess,v in zip(values,answers,strict=True)) for key,values in entry["values"].items()}
        record=entry["lab"]
        joint=record["shared"]
        confirmed=None
        if joint:
            mapping=record["symbols"]
            fields={k:joint["stock"][mapping[k]] for k in sorted(mapping)}
            correct=optimum(name,tuple(fields.values()))
            confirmed=joint["actual"]==correct and joint["predicted"]!=correct
            for i in joint["candidates"]:
                out=Program(record["model_candidates"][i-1].strip()).run(fields)
                confirmed=confirmed and type(out) is int and out==joint["predicted"]
            assert confirmed and len(joint["candidates"])>=2
        emit("grade",name=name,codes=codes,confirmed=confirmed,inputs=digest(batch))
        optimum.cache_clear()
    emit("complete",sha=digest(data),tests=len(data)*64*5)


if __name__=="__main__":
    main()

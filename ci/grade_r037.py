"""Read frozen candidates and grade all disjoint test inputs in a separate process."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.task import parse,digest
from speed_r037 import batch,MATERIALS,COUNTS
from grade_r034 import optimum
from grade_r035 import expected
from speed_r008 import emit


def main():
    data=parse((Path(os.environ["RUNNER_TEMP"])/"axi-r037.json").read_bytes())
    assert digest(data)==sys.argv[1] and set(data)==set(MATERIALS)|set(COUNTS)
    for name,r in data.items():
        items=batch(name)
        assert digest(items)==r["inputs"] and len(set(items))==64
        grader=optimum if name in MATERIALS else expected
        answers=[grader(name,x) for x in items]
        codes={k:"".join("H" if y is None else "C" if type(y) is int and y==v else "W"
                         for y,v in zip(values,answers,strict=True)) for k,values in r["values"].items()}
        emit("grade",name=name,group="material" if name in MATERIALS else "counts",
             codes=codes,inputs=digest(items),answers=digest(answers))
        optimum.cache_clear()
    emit("complete",sha=digest(data),tests=len(data)*64*3)


if __name__=="__main__":
    main()

"""Grade the retained program on old and untouched inventories only after freeze."""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.task import parse,digest
from speed_r038 import batch,old_batch,MATERIALS
from grade_r034 import optimum
from speed_r008 import emit


def main():
    data=parse((Path(os.environ["RUNNER_TEMP"])/"axi-r038.json").read_bytes())
    assert digest(data)==sys.argv[1] and set(data)==set(MATERIALS)
    for name,r in data.items():
        for group,select in [("old",old_batch),("fresh",batch)]:
            items=select(name)
            row=r["values"][group]
            assert digest(items)==row["inputs"] and len(set(items))==64
            answers=[optimum(name,x) for x in items]
            codes={k:"".join("H" if y is None else "C" if type(y) is int and y==v else "W"
                             for y,v in zip(values,answers,strict=True)) for k,values in row["outputs"].items()}
            emit("grade",name=name,group=group,codes=codes,inputs=digest(items),answers=digest(answers))
            optimum.cache_clear()
    emit("complete",sha=digest(data),tests=len(data)*2*64*3)


if __name__=="__main__":
    main()

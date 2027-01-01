"""R015: explicitly post-hoc, no model calls and no first-encounter credit."""
import sys,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from tempfile import TemporaryDirectory
from contextlib import chdir
from speed_cases14 import data,new_pair,REGRESSION
from speed_cases13 import data as previous
from speed_cases12 import TASKS,OLD,data as older
from speed_r014 import register,evaluate,emit,controls
from axi.zero_extend import extend
from axi.task import digest


def fresh(n):
    train,gate,tests=data(n)
    seen={digest(x) for part in (train,gate,tests) for x,y in part}
    if n in REGRESSION:
        seen.update(digest(x) for part in previous(n) for x,y in part)
        if n!="names":
            seen.update(digest(x) for part in older(n) for x,y in part)
        if n in TASKS:
            seen.update(digest(x) for x in TASKS[n][2]+OLD[n][2])
    rng=random.Random("R015-fresh-"+n)
    more=[]
    while len(more)<40:
        x,y=new_pair(n,rng)
        if digest(x) not in seen:
            seen.add(digest(x))
            more.append([x,y])
    return train,more[:8],more[8:]


def main():
    assert __debug__
    with TemporaryDirectory() as tmp,chdir(tmp):
        controls()
        names=(*REGRESSION,"typography")
        corpus={n:fresh(n) for n in names}
        plans={n:extend("","",train) for n,(train,_,_) in corpus.items()}
        for n,(train,gate,tests) in corpus.items():
            expr,info=plans[n]
            node,count=register(n,expr,train,gate)
            emit("local",name=n,verified=count,expression=digest(expr),heldout=digest(tests),**info)
            evaluate(n,node,tests,"local")
        emit("complete",os=sys.platform,tests=len(names)*32,model_calls=0)


if __name__=="__main__":
    main()

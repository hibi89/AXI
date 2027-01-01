"""R016: explicitly post-hoc, no model calls and no first-encounter credit."""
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
from axi.zero_extend import extend,resolve
from axi.expression import Program
from speed_r015 import fresh as prior
from speed_cases12 import score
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
    seen.update(digest(x) for part in prior(n) for x,y in part)
    rng=random.Random("R016-disjoint-"+n)
    more=[]
    while len(more)<80:
        x,y=new_pair(n,rng)
        if digest(x) not in seen:
            seen.add(digest(x))
            more.append([x,y])
    return train,more[:8],more[8:40],more[40:]



def main():
    assert __debug__
    with TemporaryDirectory() as tmp,chdir(tmp):
        controls()
        names=(*REGRESSION,"typography")
        corpus={n:fresh(n) for n in names}
        plans={}
        for n,(train,gate,tests,pool) in corpus.items():
            if n=="parcel":
                pool=[[dict(items=i,size=31),score(n,dict(items=i,size=31))] for i in range(40)]
                assert not {digest(x) for x,y in train+tests+gate}&{digest(x) for x,y in pool}
                held,reason=resolve(train,[x for x,y in pool])
                assert held is None and reason["status"]=="needs_confirmation"
                emit("blocked",**reason)
            labels={digest(x):y for x,y in pool}
            expr,info=resolve(train,[x for x,y in pool],lambda x:labels[digest(x)])
            emit("resolve",name=n,**info)
            plans[n]=expr
        for n,(train,gate,tests,_) in corpus.items():
            expr=plans[n]
            node,count=register(n,expr,train,gate)
            emit("local",name=n,verified=count,expression=digest(expr),heldout=digest(tests),
                 action="resolve",tested=40)
            evaluate(n,node,tests,"local")
            if n=="parcel":
                old=extend("","",train)[0]
                replay=prior(n)[2]
                program=Program(expr)
                before=Program(old)
                errors=[x for x,y in replay if before.run(x)!=y]
                corrected=sum(program.run(x)==y for x,y in replay)
                assert len(errors)==2 and corrected==32
                for s in range(1,33):
                    for i in range(201):
                        x=dict(items=i,size=s)
                        assert program.run(x)==score(n,x)
                emit("regression",before=old,after=expr,errors=errors,corrected=corrected,grid=6432)
        emit("complete",os=sys.platform,tests=192,model_calls=0)


if __name__=="__main__":
    main()

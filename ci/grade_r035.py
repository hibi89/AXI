"""Post-freeze reference. Only the grading process can consult these reference rules."""
from pathlib import Path
import ast
import sys,os
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.task import digest,parse
from axi.expression import Program
from zero_domains35 import TEMPLATES,rows
from speed_r008 import emit


def expected(name,x):
    a,b=x[:2]
    if name in ("boxes","empty","extra","posts"):
        n=len(range(0,a,b))
        if name=="posts":
            return len(set(range(0,a,b))|{a})
        if name=="extra":
            return len(range(x[2],n))
        if name=="empty":
            return len(range(a,n*b))
        return n
    c=x[2]
    if name=="cycles":
        return sum(a-i*b+i*c>=b for i in range(a+1))
    u=set(range(a,c+1,a))
    v=set(range(b,c+1,b))
    return len({"both":u&v,"either":u|v,"exclusive":u^v}[name])


def replay(raw,env):
    # Keep the restricted AXI interpreter, expand two-variable lcm independently.
    class Lift(ast.NodeTransformer):
        def visit_Call(self,node):
            if node.func.id!="lcm":
                return self.generic_visit(node)
            a,b=[env[arg.id] for arg in node.args]
            if not a or not b:
                return ast.Constant(0)
            common=next(i for i in range(a,a*b+1,a) if not i%b)
            return ast.Constant(common)
    return Program(ast.unparse(Lift().visit(ast.parse(raw.strip(),mode="eval")))).run(env)


def main():
    assert __debug__
    data=parse((Path(os.environ["RUNNER_TEMP"])/"axi-r035.json").read_bytes())
    assert digest(data)==sys.argv[1] and set(data)==set(TEMPLATES)
    for name,entry in data.items():
        example,*batch=rows(name)
        assert len(set(batch))==64 and example not in batch and digest(batch)==entry["hashes"]
        answers=[expected(name,x) for x in batch]
        assert len(set(answers))>=2
        codes={key:"".join("H" if y is None else "C" if y==v else "W"
                    for y,v in zip(series,answers,strict=True)) for key,series in entry["values"].items()}
        record=entry["lab"]
        joint=record["shared"]
        confirmed=None
        if joint:
            mapping=record["symbols"]
            env={k:joint["stock"][mapping[k]] for k in sorted(mapping)}
            correct=expected(name,tuple(env.values()))
            confirmed=joint["actual"]==correct and joint["predicted"]!=correct
            for i in joint["candidates"]:
                y=replay(record["model_candidates"][i-1],env)
                confirmed=confirmed and type(y) is int and y==joint["predicted"]
            assert confirmed and len(joint["candidates"])>=2
        direct=entry["direct"]
        value=expected(name,example)
        assert value==entry["example_value"]
        emit("grade",name=name,codes=codes,confirmed=confirmed,inputs=digest(batch),
             direct="H" if direct is None else "C" if direct==value else "W")
    emit("complete",sha=digest(data),tests=len(data)*64*5)


if __name__=="__main__":
    main()

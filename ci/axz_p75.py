"""Question-only expression completions. Prefix is scaffolding, never executed."""
from collections import Counter
import ast
import json
import random
import sys
from axz_p64 import (Local,request,runtime,usage,SEED,MODEL,LIMIT,WEIGHTS,BINARY,
                     bench,report,emit,dataset)
from axz_p66 import examples
from axz_p65 import Bare

ORDER = 7501
LIMITS = ("Allowed: integer arithmetic except / and **, literals, indexing, slices, comparisons, "
          "conditionals, list and dict comprehensions, no methods. Call only: "
          +", ".join(sorted(bench.FUNCTIONS))+". Use lists instead of generators.")


class Skeleton(Local):
    style = "chat"
    shapes = Counter()

    def complete(self,message):
        info = message.split("Inputs are variables: ",1)[1]
        names,objective = info.split(". Task: ",1)
        assert "\n" not in objective and all(n.isidentifier() for n in names.split(", "))
        skeleton = "def solve("+names+"):\n    # "+objective+"\n    return "
        if self.style=="raw":
            prompt = "# Python 3\n# "+LIMITS+"\n"+skeleton
        else:
            text = "Implement this Python 3 function in a single return statement. "+LIMITS+"\n"+skeleton
            prompt = ("<|im_start|>user\n"+text+" /no_think<|im_end|>\n"
                      "<|im_start|>assistant\n<think>\n\n</think>\n\n"
                      +"```python\n"+skeleton)
        r = request("/completion",dict(prompt=prompt.rstrip(),n_predict=LIMIT,temperature=0,
                    seed=SEED,cache_prompt=False,stop=["<|im_end|>","\n","```"]))
        value = r["content"].strip()
        try:
            tree = ast.parse(value,mode="eval")
            shape = type(tree.body).__name__
            forbidden = {type(n).__name__ for n in ast.walk(tree)
                         if type(n) in (ast.Attribute,ast.GeneratorExp,ast.Tuple,ast.Div,ast.Pow)}
            if forbidden:
                shape = "+".join(sorted(forbidden))
        except (SyntaxError,ValueError,RecursionError):
            shape = "empty" if not value else "syntax"
        self.shapes[(self.style,shape)] += 1
        r["content"] = json.dumps({"expression":value})
        return r


class Raw(Skeleton):
    style = "raw"


def run():
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    tasks,oracle,a,b = dataset()
    tasks = [t for t in tasks if t["id"] not in examples()]
    assert len(tasks)==30
    methods = [Bare,Skeleton,Raw]
    rows = {m:[] for m in methods}
    random.Random(ORDER).shuffle(tasks)
    with runtime() as (child,ms):
        emit(method="manifest",tested=0,missed=0,requests=a,oracle=b,weights=WEIGHTS[2],
             binary=BINARY[2],order=ORDER,seed=SEED,limit=LIMIT,context=1024,start_ms=ms)
        for i,t in enumerate(tasks):
            k = i%len(methods)
            for m in methods[k:]+methods[:k]:
                rows[m].append(bench.measure(t,oracle[t["id"]],"model",{},MODEL,"B0",m))
        for m in methods:
            report(m.__name__,rows[m])
        emit(method="shapes",tested=0,missed=0,types={":".join(k):v for k,v in Skeleton.shapes.items()})
        emit(method="server",tested=0,missed=0,peak_kib=usage(child.pid))

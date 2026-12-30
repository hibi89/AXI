"""Translate a fixed subset of AST constructs into AXI's existing language. Never eval."""
import ast
import random
import sys
from axz_p75 import Skeleton
from axz_p64 import (usage,SEED,MODEL,LIMIT,WEIGHTS,BINARY,bench,report,emit,dataset,runtime)
from axz_p66 import examples
from axi.task import parse
from axi.expression import ALLOWED

METHODS = {"get":(1,2),"strip":(0,1),"lower":(0,),"split":(0,1,2),
           "join":(1,),"count":(1,),"keys":(0,)}


class Adapter(ast.NodeTransformer):
    def visit_Call(self,node):
        self.generic_visit(node)
        if node.keywords:
            return node
        if isinstance(node.func,ast.Attribute):
            name = node.func.attr
            if len(node.args) in METHODS.get(name,()):
                node.args.insert(0,node.func.value)
                node.func = ast.Name(id=name,ctx=ast.Load())
        if (isinstance(node.func,ast.Name) and node.func.id in ("sum","min","max","sorted")
                and len(node.args)==1 and isinstance(node.args[0],ast.GeneratorExp)):
            gen = node.args[0]
            node.args[0] = ast.ListComp(elt=gen.elt,generators=gen.generators)
        return node


def convert(source):
    if not isinstance(source,str) or len(source)>2048:
        raise ValueError("source size")
    tree = ast.parse(source,mode="eval")
    if len(list(ast.walk(tree)))>256:
        raise ValueError("node limit")
    tree = Adapter().visit(tree)
    if any(type(n) not in ALLOWED for n in ast.walk(tree)):
        raise ValueError("unsupported form")
    result = ast.unparse(tree)
    bench.Program(result)
    return result


def check():
    for raw,x,y in [("obj.get('a',5)",dict(obj={"a":0}),0),
                    ("' '.join(s.split())",dict(s="a  b"),"a b"),
                    ("sum(v for v in values if v>0)",dict(values=[1,-4,7]),8),
                    ("s.strip().lower()",dict(s=" A "),"a")]:
        assert bench.Program(convert(raw)).run(x)==y
    for raw in ("obj.values()","s.upper()","a.b","sum(x for x in xs)+bad.f()",
                "any(x for x in xs)","obj.get(k,default=1)","a ** 3","(1,2)","[a]*99999999 if"):
        try:
            convert(raw)
        except bench.ERRORS:
            continue
        raise AssertionError("should reject")
    emit(method="adapter",tested=13,missed=0)


class Capture(Skeleton):
    def complete(self,message):
        r = super().complete(message)
        Replay.value = parse(r["content"])["expression"]
        return r


class Replay:
    value = None
    def __init__(self,name,limit):
        self.history = []
    def generate(self,message):
        return {"expression":convert(self.value)}


def run():
    check()
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    tasks,oracle,a,b = dataset()
    tasks = [t for t in tasks if t["id"] not in examples()]
    random.Random(7601).shuffle(tasks)
    before,after = [],[]
    with runtime() as (child,ms):
        emit(method="manifest",tested=0,missed=0,requests=a,oracle=b,weights=WEIGHTS[2],
             binary=BINARY[2],order=7601,seed=SEED,limit=LIMIT,context=1024,start_ms=ms)
        for t in tasks:
            Replay.value = None
            args = (t,oracle[t["id"]],"model",{},MODEL,"B0")
            r = bench.measure(*args,Capture)
            before.append(r)
            after.append(bench.measure(*args,Replay) if not r["candidate_hash"] else dict(r,usage=[],wall_ns=0))
        report("raw",before)
        report("after",after)
        emit(method="server",tested=0,missed=0,peak_kib=usage(child.pid))

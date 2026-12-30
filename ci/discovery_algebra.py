"""Enumerate shallow integer expressions. Only confirm candidates through the AXI interpreter."""
from dataclasses import dataclass
import ast
import operator
import keyword
import re
from discovery_solver import fitness

OPS = {"+":operator.add,"-":operator.sub,"*":operator.mul,"//":operator.floordiv,
       "%":operator.mod,"min":min,"max":max}
COMMUTES = {"+","*","min","max"}
TYPE = {ast.Add:"+",ast.Sub:"-",ast.Mult:"*",ast.FloorDiv:"//",ast.Mod:"%"}


@dataclass(frozen=True)
class Expr:
    code: str
    values: tuple
    inputs: frozenset
    ops: tuple


def eligible(t):
    names = t["inputs"]
    if not 1<=len(names)<=3 or len(set(names))!=len(names) or not 3<=len(t["examples"])<=16:
        return False
    if any(not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,29}",k) or keyword.iskeyword(k)
           or k in ("min","max","abs") for k in names):
        return False
    return all(set(x)==set(names) and all(type(z) is int and abs(z)<=1000000 for z in [y,*x.values()])
               for x,y in t["examples"])


def join(op,a,b):
    if op in COMMUTES and a.code>b.code:
        return None
    if op in ("//","%") and 0 in b.values:
        return None
    fn = OPS[op]
    values = tuple(fn(x,y) for x,y in zip(a.values,b.values))
    if any(v.bit_length()>96 for v in values):
        return None
    code = f"{op}({a.code},{b.code})" if op in ("min","max") else f"({a.code}{op}{b.code})"
    return Expr(code,values,a.inputs|b.inputs,a.ops+b.ops+(op,))


def prior(src):
    out = []
    for n in ast.walk(ast.parse(src,mode="eval")):
        if isinstance(n,ast.BinOp) and type(n.op) in TYPE:
            out.append(TYPE[type(n.op)])
        elif isinstance(n,ast.Call) and isinstance(n.func,ast.Name):
            out.append(n.func.id)
    return set(out)


def enumerate_plans(t,cap=64):
    if not eligible(t):
        return [],0
    pairs = t["examples"]
    target = tuple(y for x,y in pairs)
    names = frozenset(t["inputs"])
    original = prior(t["source"])
    terminals = [Expr(k,tuple(x[k] for x,y in pairs),frozenset([k]),()) for k in t["inputs"]]
    terminals += [Expr(str(v),(v,)*len(pairs),frozenset(),()) for v in (0,1,2)]
    pool = list(terminals)
    for a in terminals:
        for b in terminals:
            if not (a.inputs or b.inputs):
                continue
            for op in OPS:
                r = join(op,a,b)
                if r and r.values not in (a.values,b.values):
                    pool.append(r)
    def rank(e):
        return len(set(e.ops)-original),len(e.ops),len(original-set(e.ops)),len(e.code),e.code
    hits = {e.code:e for e in pool if e.values==target and e.inputs==names}
    attempts = len(pool)
    for a in pool:
        for b in pool:
            if a.inputs|b.inputs!=names:
                continue
            for op,fn in OPS.items():
                if op in COMMUTES and a.code>b.code:
                    continue
                attempts += 1
                if op in ("//","%") and 0 in b.values:
                    continue
                if not all(fn(x,y)==z for x,y,z in zip(a.values,b.values,target)):
                    continue
                r = join(op,a,b)
                if r:
                    hits[r.code] = r
            if len(hits)>4*cap:
                hits = {r.code:r for r in sorted(hits.values(),key=rank)[:cap]}
    ranked = sorted(hits.values(),key=rank)[:cap]
    return [e.code for e in ranked if fitness(e.code,pairs)==len(pairs)],attempts

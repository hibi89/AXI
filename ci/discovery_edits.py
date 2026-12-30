"""Generate bounded single-site edits over the project's existing expression language."""
import ast
from copy import deepcopy
from itertools import combinations
from time import monotonic
from discovery_solver import Program,fitness,digest,ERRORS

ARITH = (ast.Add,ast.Sub,ast.Mult,ast.FloorDiv,ast.Mod)
ORDER = (ast.Lt,ast.LtE,ast.Gt,ast.GtE,ast.Eq,ast.NotEq)
PAIRED = {"max":"min","min":"max","all":"any","any":"all"}


def alternatives(n,names,extended):
    if isinstance(n,ast.BinOp):
        for op in ARITH:
            if not isinstance(n.op,op):
                yield "arith",ast.BinOp(n.left,op(),n.right)
        yield "swap",ast.BinOp(n.right,n.op,n.left)
    if isinstance(n,ast.Compare):
        for i,op in enumerate(n.ops):
            options = (ast.In,ast.NotIn) if isinstance(op,(ast.In,ast.NotIn)) else ORDER
            for replaced in options:
                if not isinstance(op,replaced):
                    ops = list(n.ops)
                    ops[i] = replaced()
                    yield "compare",ast.Compare(n.left,ops,n.comparators)
    if isinstance(n,ast.BoolOp):
        op = ast.Or if isinstance(n.op,ast.And) else ast.And
        yield "bool",ast.BoolOp(op(),n.values)
    if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in PAIRED:
        yield "call",ast.Call(ast.Name(PAIRED[n.func.id],ast.Load()),n.args,[])
    if isinstance(n,ast.Constant) and type(n.value) is int:
        for v in sorted({n.value+1,n.value-1,0,1,2}-{n.value}):
            yield "constant",ast.Constant(v)
    if isinstance(n,ast.UnaryOp):
        yield "unsigned",n.operand
    if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load) and n.id in names:
        for v in names:
            if v!=n.id:
                yield "rename",ast.Name(v,ast.Load())
    if isinstance(n,ast.List) and 2<=len(n.elts)<=6:
        for i,j in combinations(range(len(n.elts)),2):
            arr = list(n.elts)
            arr[i],arr[j] = arr[j],arr[i]
            yield "reorder",ast.List(arr,ast.Load())
    if isinstance(n,ast.IfExp):
        yield "branches",ast.IfExp(n.test,n.orelse,n.body)
    if not extended:
        return
    if isinstance(n,(ast.Name,ast.BinOp,ast.Subscript,ast.Call)):
        for op in (ast.Add,ast.Sub):
            yield "off_by_one",ast.BinOp(n,op(),ast.Constant(1))
        for name in ("abs","len","lower"):
            yield "wrap",ast.Call(ast.Name(name,ast.Load()),[n],[])
        yield "negate",ast.UnaryOp(ast.USub(),n)
    if isinstance(n,ast.Subscript) and not isinstance(n.slice,ast.Slice):
        yield "index",n.slice
        for k in (0,-1):
            yield "edge",ast.Subscript(n.value,ast.Constant(k),ast.Load())
    if isinstance(n,ast.BinOp) and isinstance(n.op,ast.FloorDiv):
        # Non-negative numerator / positive denominator. Candidate still needs verification.
        top = ast.BinOp(ast.BinOp(n.left,ast.Add(),n.right),ast.Sub(),ast.Constant(1))
        yield "round_up",ast.BinOp(top,ast.FloorDiv(),n.right)


def edits(src,names,extended=False):
    tree = ast.parse(src,mode="eval")
    seen = {ast.unparse(tree)}
    for parent in ast.walk(tree):
        for field,obj in ast.iter_fields(parent):
            for i,n in enumerate(obj if isinstance(obj,list) else [obj]):
                if not isinstance(n,ast.expr) or not isinstance(getattr(n,"ctx",ast.Load()),ast.Load):
                    continue
                if isinstance(parent,ast.Call) and field=="func":
                    continue
                for kind,changed in alternatives(n,names,extended):
                    islist = isinstance(obj,list)
                    try:
                        if islist:
                            obj[i] = changed
                        else:
                            setattr(parent,field,changed)
                        candidate = ast.unparse(tree)
                    finally:
                        if islist:
                            obj[i] = n
                        else:
                            setattr(parent,field,n)
                    if candidate in seen:
                        continue
                    seen.add(candidate)
                    try:
                        Program(candidate)
                    except ERRORS:
                        continue
                    yield kind,candidate
                    if len(seen)>512:
                        return


def search(packet,extended):
    src = packet["source"]
    matches = []
    n = 0
    for kind,e in edits(src,packet["inputs"],extended):
        n += 1
        if fitness(e,packet["examples"])==len(packet["examples"]):
            matches.append((kind,e))
    return n,matches


def choose(packet,extended,unique):
    start = monotonic()
    count,hits = search(packet,extended)
    selected = hits[0] if hits and (not unique or len(hits)==1) else None
    return selected[1] if selected else None,dict(calls=0,ms=round((monotonic()-start)*1000,2),
        count=count,matches=len(hits),change=selected[0] if selected else None)

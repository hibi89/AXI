"""Bounded local edits guided by a generated conjecture. No reference outputs."""
import ast
import copy
from .zero_discover import discover
from .zero_selfcheck import normalize, screen
from .zero_recheck import variations
from .backend40 import ERRORS


def as_predicate(raw):
    """Make a value-only branch into a conjectured equality, never execute Python."""
    def lower(node):
        if isinstance(node, ast.IfExp):
            node.body = lower(node.body)
            node.orelse = lower(node.orelse)
        elif not isinstance(node, (ast.Compare, ast.BoolOp)) and not any(
                isinstance(n, ast.Name) and n.id == "result" for n in ast.walk(node)):
            node = ast.Compare(ast.Name("result", ast.Load()), [ast.Eq()], [node])
        return node
    try:
        root = ast.parse(normalize(raw), mode="eval")
        root.body = lower(root.body)
        return normalize(ast.unparse(root))
    except ERRORS:
        return raw


def edits(raw, shape):
    try:
        root = ast.parse(normalize(raw), mode="eval")
    except ERRORS:
        return
    if shape != "ints":
        for suffix in (" + 1", " - 1"):
            yield "(" + raw + ")" + suffix
        yield "abs(" + raw + ")"
    else:
        yield "sorted(" + raw + ")"
        yield "(" + raw + ")[::-1]"
    if shape != "ints":
        for i, node in enumerate(ast.walk(root)):
            if isinstance(node, ast.IfExp):
                for attr in ("body", "orelse"):
                    for op in (ast.Add(), ast.Sub()):
                        tree = copy.deepcopy(root)
                        branch = list(ast.walk(tree))[i]
                        setattr(branch, attr, ast.BinOp(getattr(branch,attr), op, ast.Constant(1)))
                        yield ast.unparse(tree)
    opposites = {ast.Lt:ast.LtE, ast.LtE:ast.Lt, ast.Gt:ast.GtE, ast.GtE:ast.Gt,
                 ast.Add:ast.Sub, ast.Sub:ast.Add, ast.Eq:ast.NotEq, ast.NotEq:ast.Eq}
    for i, node in enumerate(ast.walk(root)):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            for delta in (-1,1):
                tree = copy.deepcopy(root)
                list(ast.walk(tree))[i].value += delta
                yield ast.unparse(tree)
        if isinstance(node, ast.Compare) and len(node.ops)==1 and type(node.ops[0]) in opposites:
            tree = copy.deepcopy(root)
            list(ast.walk(tree))[i].ops[0] = opposites[type(node.ops[0])]()
            yield ast.unparse(tree)
        if isinstance(node, ast.BinOp) and type(node.op) in opposites:
            tree = copy.deepcopy(root)
            list(ast.walk(tree))[i].op = opposites[type(node.op)]()
            yield ast.unparse(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("min","max"):
            tree = copy.deepcopy(root)
            list(ast.walk(tree))[i].func.id = "max" if node.func.id=="min" else "min"
            yield ast.unparse(tree)


def repair(sources, conjecture, probes, shape, fields):
    auto, audit = discover(sources, conjecture, probes, shape, fields)
    if auto or audit["state"]!="contradiction":
        return auto, dict(reason="unchanged")
    pool = {}
    for raw in sources:
        for edit in edits(raw,shape):
            pool[edit] = None
            if len(pool)>=24:
                break
        if len(pool)>=24:
            break
    winners = {}
    batch = probes + [x for group in variations(probes,fields).values() for x in group]
    for edit in pool:
        clean, detail = discover([edit,edit],conjecture,probes,shape,fields)
        if detail["state"]=="selected":
            _, values, _ = screen(clean,batch,shape)
            if values is not None:
                winners.setdefault(tuple(values),clean)
    return (next(iter(winners.values())) if len(winners)==1 else None), dict(
        reason="edited" if len(winners)==1 else "hold", attempts=len(pool), signatures=len(winners))

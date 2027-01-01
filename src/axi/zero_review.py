"""Treat a generated validator as a hypothesis. No task name or reference answers."""
import ast
import copy
from .zero_recheck import recheck
from .zero_discover import evaluate_rule, mutants
from .zero_selfcheck import normalize
from .zero_lower import repair
from .expression import Program
from .backend40 import ERRORS


def alternatives(text):
    root = ast.parse(normalize(text), mode="eval")
    if isinstance(root.body, ast.BoolOp) and isinstance(root.body.op, ast.And):
        for i in range(len(root.body.values)):
            expr = copy.deepcopy(root.body)
            expr.values.pop(i)
            yield "drop_clause", ast.unparse(expr if len(expr.values)>1 else expr.values[0])
    swap = {ast.Gt:ast.GtE, ast.GtE:ast.Gt, ast.Lt:ast.LtE, ast.LtE:ast.Lt,
            ast.Eq:ast.NotEq, ast.NotEq:ast.Eq}
    for i, node in enumerate(ast.walk(root)):
        if isinstance(node, ast.Compare) and len(node.ops)==1 and type(node.ops[0]) in swap:
            tree = copy.deepcopy(root)
            list(ast.walk(tree))[i].ops[0] = swap[type(node.ops[0])]()
            yield "boundary", ast.unparse(tree)
        if isinstance(node, ast.Constant) and type(node.value) is int:
            for delta in (-1,1):
                tree = copy.deepcopy(root)
                list(ast.walk(tree))[i].value += delta
                yield "offset", ast.unparse(tree)


def challenge(rule, solver, batch, shape):
    """A disagreement is a witness, not proof the solution is right."""
    hits = 0
    try:
        pred = Program(normalize(rule))
        for i,x in enumerate(batch):
            y = solver.run(x)
            if not evaluate_rule(pred,x,y):
                return "conflict", i
            changed = [z for z in mutants(y) if z!=y and (shape!="count" or z>=0)]
            if any(not evaluate_rule(pred,x,z) for z in changed):
                hits += 1
    except ERRORS:
        return "invalid", None
    return ("pass" if hits*4>=len(batch) else "weak"), None


def review(sources, rule, probes, check, shape, fields):
    if len(check)!=len(probes) or not 12<=len(check)<=48:
        raise ValueError("check budget")
    previous,_ = repair(sources,rule,probes,shape,fields)
    base,info = recheck(sources,probes,shape,fields)
    log = dict(action="no_quorum", rule=None)
    if not base or info["mode"]!="agreement":
        return previous,log
    solver = Program(base)
    status,idx = challenge(rule,solver,probes,shape)
    log.update(status=status,witness=idx)
    if status=="pass":
        status,_ = challenge(rule,solver,check,shape)
        log.update(action="confirmed" if status=="pass" else "new_conflict",
                   rule=rule if status=="pass" else None)
        return (previous if status=="pass" else None),log
    if status!="conflict":
        log.update(action="unusable")
        return previous,log
    # Search only on the first partition, commit to a single edit before confirmation.
    options=[]
    for pos,(op,text) in enumerate(alternatives(rule)):
        if pos>=24:
            break
        if challenge(text,solver,probes,shape)[0]=="pass":
            options.append((op,text))
    log.update(action="unresolved",edits=len(options))
    if len(options)!=1:
        return previous,log
    op,text=options[0]
    fresh,meta=recheck(sources,check,shape,fields)
    if (meta["mode"]!="agreement" or fresh!=base or
            challenge(text,solver,check,shape)[0]!="pass"):
        log.update(action="confirmation_failed")
        return previous,log
    chosen,_=repair(sources,text,probes,shape,fields)
    if chosen!=base:
        return previous,log
    log.update(action=op,rule=text)
    return chosen,log

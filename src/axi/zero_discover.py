"""Untrusted conjectures in the same bounded language as the solver."""
from .zero_selfcheck import normalize
from .zero_recheck import recheck, variations
from .expression import Program
from .backend40 import ERRORS
from .task import canonical


def evaluate_rule(rule, x, y):
    value = rule.run(dict(x, result=y))
    if type(value) is not bool:
        raise ValueError("non-boolean")
    return value


def mutants(y):
    if type(y) is int:
        return [y-1, y+1, 0, -y, 2*y+7]
    return [[], y[::-1], y[:-1], y+[0], [v+1 for v in y]]


def discover(sources, conjecture, probes, shape, fields):
    """No task ID, per-task rules, or scorer. Supports integer and int list tasks."""
    if shape not in ("int","count","ints") or "result" in fields or len(sources) not in (2,3):
        raise ValueError("contract")
    fallback, _ = recheck(sources, probes, shape, fields)
    audit = dict(state="unusable", checks=[], witness=None)
    try:
        predicate = Program(normalize(conjecture))
    except ERRORS:
        return fallback, audit
    batch = probes + [x for group in variations(probes,fields).values() for x in group]
    survivors = {}
    for raw in sources:
        clean, _ = recheck([raw,raw], probes, shape, fields)
        if clean is None:
            audit["checks"].append("invalid_candidate")
            continue
        solver = Program(clean)
        signature = []
        discriminates = 0
        try:
            for i, x in enumerate(batch):
                y = solver.run(x)
                if not evaluate_rule(predicate,x,y):
                    if audit["witness"] is None:
                        audit["witness"] = dict(x=x, output=y)
                    audit["checks"].append("violated")
                    break
                signature.append(canonical(y))
                if i < len(probes) and any(not evaluate_rule(predicate,x,z) for z in mutants(y)):
                    discriminates += 1
            else:
                if discriminates >= len(probes)//4:
                    survivors.setdefault(tuple(signature),clean)
                    audit["checks"].append("survived")
                else:
                    audit["checks"].append("weak")
        except ERRORS:
            audit["checks"].append("invalid_check")
    if len(survivors)==1:
        audit["state"]="selected"
        return next(iter(survivors.values())), audit
    if survivors:
        audit["state"]="ambiguous"
    elif "violated" in audit["checks"]:
        audit["state"]="contradiction"
        return None, audit
    return fallback, audit

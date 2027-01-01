"""Experimental checks for independent input fields known to matter."""
import ast
from collections import Counter
from .backend40 import ERRORS
from .zero_selfcheck import screen


def variations(probes, required):
    # Contract must allow these cross-combinations.
    if not 2 <= len(probes) <= 48 or len(required) > 8:
        raise ValueError("probe budget")
    return {k: [dict(x, **{k: probes[i-1][k]}) for i, x in enumerate(probes)]
            for k in required}


def unwrap(source, shape):
    if not isinstance(source, str) or not 0 < len(source) <= 2048:
        return None
    try:
        node = ast.parse(source.strip(), mode="eval").body
        if len(list(ast.walk(node))) > 256:
            return None
        scalar = shape in ("int", "count")
        if scalar:
            if not isinstance(node, ast.Subscript) or ast.unparse(node.slice) != "0":
                return None
            node = node.value
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "sum" and not node.keywords and node.args
                and isinstance(node.args[0], ast.ListComp)):
            return None
        if scalar and len(node.args) == 1:
            return ast.unparse(node)
        if not scalar and (len(node.args) == 1 or
                           len(node.args) == 2 and ast.unparse(node.args[1]) == "[]"):
            return ast.unparse(node.args[0])
    except ERRORS:
        return None


def recheck(sources, probes, shape, required):
    if shape not in ("count", "int", "ints", "strings") or len(sources) not in (2, 3):
        raise ValueError("contract")
    variants = variations(probes, required)
    accepted, trace = [], []
    for source in sources:
        clean, values, diag = screen(source, probes, shape)
        event = dict(initial=diag["issue"], repaired=False)
        trace.append(event)
        if clean is None:
            repair = unwrap(source, shape)
            if repair:
                clean, values, diag = screen(repair, probes, shape)
                event.update(repaired=True)
        event.update(issue=diag["issue"])
        if clean is None:
            continue
        signature = list(values)
        for key, batch in variants.items():
            _, changed, test = screen(clean, batch, shape)
            if changed is None or changed == values:
                event.update(issue=test["issue"] if changed is None else "insensitive", field=key)
                break
            signature.extend(changed)
        else:
            accepted.append((clean, tuple(signature)))
    counts = Counter(sig for _, sig in accepted)
    for clean, sig in accepted:
        if counts[sig] >= 2 or len(accepted) == 1:
            return clean, dict(mode="agreement" if counts[sig] >= 2 else "single", trace=trace)
    return None, dict(mode="hold", trace=trace)

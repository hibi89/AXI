"""Optional declarative checks. Only for trusted, predeclared task properties."""
from .expression import Program
from .backend40 import ERRORS
from .zero_selfcheck import screen
from .task import canonical


def mirrors(x, rules):
    for rule in rules:
        if rule[0] == "permutation":
            key = rule[1]
            yield dict(x, **{key: x[key][::-1]})
            yield dict(x, **{key: sorted(x[key])})


def validate(source, probes, shape, rules):
    if not source:
        return None, "hold"
    if not rules:
        return source, "no_extra_rules"
    def issue(candidate):
        clean, _, diag = screen(candidate, probes, shape)
        if clean is None:
            return diag["issue"]
        program = Program(clean)
        try:
            for x in probes:
                y = program.run(x)
                for kind, *keys in rules:
                    args = [x[k] for k in keys]
                    if kind == "partition":
                        total, limit = args
                        if sum(y) != total or any(not 0 < item <= limit for item in y):
                            return kind
                    elif kind == "bounded":
                        if any(y > limit for limit in args):
                            return kind
                    elif kind == "rounding":
                        amount, step = args
                        if y % step or y >= amount + step:
                            return kind
                    elif kind == "member":
                        if args[0] and y not in args[0]:
                            return kind
                    elif kind != "permutation":
                        return "unknown_rule"
                if any(canonical(program.run(z)) != canonical(y) for z in mirrors(x, rules)):
                    return "permutation"
        except ERRORS as err:
            return type(err).__name__
        return None
    failure = issue(source)
    if failure is None:
        return source, "pass"
    # Only sort a declared order-invariant free input. Avoid shadowing.
    if failure == "permutation":
        import ast
        tree = ast.parse(source, mode="eval")
        for kind, *fields in rules:
            if kind != "permutation":
                continue
            key, = fields
            if any(isinstance(n, ast.Name) and n.id == key and isinstance(n.ctx, ast.Store)
                   for n in ast.walk(tree)):
                continue
            class SortInput(ast.NodeTransformer):
                def visit_Name(self, node):
                    if node.id == key:
                        return ast.Call(ast.Name("sorted", ast.Load()), [node], [])
                    return node
            repaired = ast.unparse(SortInput().visit(tree))
            if issue(repaired) is None:
                return repaired, "sorted_input"
            break
    return None, failure

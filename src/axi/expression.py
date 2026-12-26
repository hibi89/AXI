"""Interpret bounded JSON expressions. Never compile, eval or call attributes."""
import ast
import operator

from .task import canonical, require

BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
          ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
COMPARE = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
           ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
           ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b}


def bounded_range(*args):
    result = range(*args)
    require(len(result) <= 512, "range limit")
    return list(result)


def join(sep, values):
    require(type(sep) is str and type(values) is list, "join types")
    require(len(sep) * len(values) + sum(len(x) for x in values) <= 4096, "join limit")
    return sep.join(values)


FUNCTIONS = {
    "len": len, "sum": sum, "min": min, "max": max, "sorted": sorted,
    "all": all, "any": any, "abs": abs, "range": bounded_range,
    "lower": str.lower, "strip": str.strip, "split": str.split, "join": join,
    "get": dict.get, "merge": lambda a, b: a | b,
    "distinct": lambda values: list(dict.fromkeys(values)),
    "count": list.count, "keys": lambda obj: list(dict.keys(obj)),
    "first": lambda values, default: values[0] if values else default,
}
ALLOWED = {ast.Expression, ast.Constant, ast.Name, ast.Load, ast.Store, ast.List, ast.Dict,
           ast.ListComp, ast.DictComp, ast.comprehension, ast.Call, ast.UnaryOp, ast.USub, ast.Not,
           ast.BinOp, ast.IfExp, ast.BoolOp, ast.And, ast.Or, ast.Compare, ast.Subscript,
           ast.Slice, *BINARY, *COMPARE}


def check(value, depth=0, budget=None):
    if budget is None:
        budget = [4096]
    budget[0] -= 1
    require(budget[0] >= 0 and depth <= 12, "value limits")
    if type(value) is list or type(value) is dict:
        require(len(value) <= 512, "collection limit")
        for key in value:
            if type(value) is dict:
                require(type(key) is str and len(key) <= 256, "JSON key")
                budget[0] -= len(key)
                check(value[key], depth+1, budget)
            else:
                check(key, depth+1, budget)
    elif type(value) is str:
        budget[0] -= len(value)
        require(budget[0] >= 0, "string quota")
    else:
        require(value is None or type(value) is bool or
                (type(value) is int and value.bit_length() <= 96), "scalar type")
    return value


class Program:
    limit = 20000

    def __init__(self, text):
        require(type(text) is str and 1 <= len(text) <= 2048, "expression length")
        tree = ast.parse(text, mode="eval")
        nodes = list(ast.walk(tree))
        require(len(nodes) <= 256, "expression size")
        for n in nodes:
            require(type(n) in ALLOWED, "unknown operation")
            if isinstance(n, ast.Call):
                require(type(n.func) is ast.Name and n.func.id in FUNCTIONS and not n.keywords,
                        "call target")
            if isinstance(n, ast.comprehension):
                require(type(n.target) is ast.Name and not n.is_async, "comprehension target")
            if isinstance(n, ast.Name):
                require(not n.id.startswith("_"), "private name")
            if isinstance(n, ast.Constant):
                check(n.value)
            if isinstance(n, ast.Dict):
                require(None not in n.keys, "unpacking")
        self.root = tree.body

    def run(self, inputs):
        require(type(inputs) is dict, "input type")
        self.remaining = self.limit
        result = self.visit(self.root, check(inputs))
        require(len(canonical(result)) <= 32768, "result quota")
        return result

    def visit(self, node, env):
        self.remaining -= 1
        require(self.remaining >= 0, "instruction budget")
        return check(self.compute(node, env))

    def compute(self, n, env):
        def v(child):
            return self.visit(child, env)
        if isinstance(n, ast.Constant):
            return n.value
        if isinstance(n, ast.Name):
            return env[n.id]
        if isinstance(n, ast.List):
            return [v(x) for x in n.elts]
        if isinstance(n, ast.Dict):
            return {v(k): v(x) for k, x in zip(n.keys, n.values)}
        if isinstance(n, ast.Call):
            args = [v(x) for x in n.args]
            return FUNCTIONS[n.func.id](*args)
        if isinstance(n, ast.UnaryOp):
            return not v(n.operand) if isinstance(n.op, ast.Not) else -v(n.operand)
        if isinstance(n, ast.BinOp):
            a, b = v(n.left), v(n.right)
            if not (type(n.op) is ast.Add and type(a) is type(b) and type(a) in (str, list)):
                require(type(a) is int and type(b) is int, "integer operation")
            return BINARY[type(n.op)](a, b)
        if isinstance(n, ast.BoolOp):
            for x in n.values:
                value = v(x)
                if bool(value) == isinstance(n.op, ast.Or):
                    break
            return value
        if isinstance(n, ast.Compare):
            left = v(n.left)
            for op, right in zip(n.ops, n.comparators):
                other = v(right)
                if not COMPARE[type(op)](left, other):
                    return False
                left = other
            return True
        if isinstance(n, ast.IfExp):
            return v(n.body) if v(n.test) else v(n.orelse)
        if isinstance(n, ast.Subscript):
            idx = n.slice
            if isinstance(idx, ast.Slice):
                idx = slice(*(None if x is None else v(x) for x in (idx.lower, idx.upper, idx.step)))
            else:
                idx = v(idx)
            return v(n.value)[idx]
        if isinstance(n, (ast.ListComp, ast.DictComp)):
            output = [] if isinstance(n, ast.ListComp) else {}
            # Values are immutable to the expression language. Account for each addition
            # at its nested depth, then visit() still checks the complete final result.
            budget = [4095]  # check() charges one unit for the root container.
            charges = {}
            def walk(level, scope):
                if level == len(n.generators):
                    if type(output) is list:
                        item = self.visit(n.elt, scope)
                        require(len(output) < 512, "collection limit")
                        check(item, 1, budget)
                        output.append(item)
                    else:
                        key = self.visit(n.key, scope)
                        value = self.visit(n.value, scope)
                        require(type(key) is str and len(key) <= 256, "JSON key")
                        require(key in output or len(output) < 512, "collection limit")
                        budget[0] += charges.get(key, 0)
                        before = budget[0]
                        budget[0] -= len(key)
                        check(value, 1, budget)
                        charges[key] = before - budget[0]
                        output[key] = value
                    return
                gen = n.generators[level]
                for item in self.visit(gen.iter, scope):
                    self.remaining -= 1
                    require(self.remaining >= 0, "loop budget")
                    nested = {**scope, gen.target.id: item}
                    if all(self.visit(cond, nested) for cond in gen.ifs):
                        walk(level+1, nested)
            walk(0, env)
            return output
        raise ValueError("unknown expression")

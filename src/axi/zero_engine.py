"""Exact allocation and short, independently checkable integer certificates.

A slot consumes q interchangeable, individually chosen units from a nonempty
subset. An alternative consumes a whole fixed vector. The two meanings never
share a solver. No model code, filesystem or network is used here.
"""
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from itertools import product

MAX_UNITS = 10**12
MAX_COST = 10**6


class Hold(ValueError):
    """An incomplete or unsupported problem. Never treat this as a zero answer."""


def need(condition, reason):
    if not condition:
        raise Hold(reason)


def natural(n, upper):
    return type(n) is int and 0 <= n <= upper


@dataclass(frozen=True)
class Plan:
    names: tuple[str, ...]
    # (bit mask of permissible materials, units required for one output)
    slots: tuple[tuple[int, int], ...] = ()
    # Alternatively, choose one complete recipe for each output.
    recipes: tuple[tuple[int, ...], ...] = ()

    def __post_init__(self):
        n = len(self.names)
        need(1 <= n <= 8 and len(set(self.names)) == n and all(
            type(k) is str and 1 <= len(k) <= 48 for k in self.names), "materials")
        need(bool(self.slots) != bool(self.recipes), "choose_one_constraint_form")
        if self.slots:
            need(len(self.slots) <= 24, "too_many_requirements")
            for mask, count in self.slots:
                need(natural(mask, (1 << n)-1) and mask and
                     natural(count, MAX_COST) and count, "invalid_slot")
        else:
            need(len(self.recipes) == 2, "two_alternatives_only")
            for row in self.recipes:
                need(len(row) == n and all(natural(v, MAX_COST) for v in row)
                     and any(row), "invalid_recipe")

    def stock(self, supply):
        need(type(supply) is dict and set(supply) == set(self.names), "stock_mismatch")
        x = tuple(supply[name] for name in self.names)
        need(all(natural(v, MAX_UNITS) for v in x), "invalid_stock")
        return x

    def describe(self):
        if self.slots:
            return dict(kind="slots", materials=list(self.names), needs=[
                dict(allowed=[s for i, s in enumerate(self.names) if mask & (1 << i)],
                     units=units) for mask, units in self.slots])
        return dict(kind="alternatives", materials=list(self.names),
                    recipes=[dict(zip(self.names, row)) for row in self.recipes])


@lru_cache(maxsize=128)
def inequalities(plan):
    """For every set of sources count all slots that cannot escape this set."""
    need(plan.slots, "not_slots")
    rows = []
    for subset in range(1, 1 << len(plan.names)):
        forced = sum(q for mask, q in plan.slots if mask & ~subset == 0)
        if forced:
            ids = tuple(i for i in range(len(plan.names)) if subset & (1 << i))
            rows.append((ids, forced))
    return tuple(rows)


def _route(plan, x, units):
    # Integer paths give a feasible allocation. Reverse edges let a flexible
    # demand give stock back to a more restricted one.
    n, m = len(x), len(plan.slots)
    start, end = n+m, n+m+1
    cap = [dict() for _ in range(end+1)]

    def link(i, j, amount):
        cap[i][j] = amount
        cap[j][i] = 0

    for i, v in enumerate(x):
        link(start, i, v)
    remaining = 0
    for j, (mask, qty) in enumerate(plan.slots, n):
        link(j, end, qty*units)
        remaining += qty*units
        for i in range(n):
            if mask & (1 << i):
                link(i, j, qty*units)
    while remaining:
        parent = {start: None}
        todo = deque([start])
        while todo and end not in parent:
            u = todo.popleft()
            for v, c in cap[u].items():
                if c > 0 and v not in parent:
                    parent[v] = u
                    todo.append(v)
        if end not in parent:
            raise ArithmeticError("capacity certificate failed")
        step = remaining
        cur = end
        while cur != start:
            step = min(step, cap[parent[cur]][cur])
            cur = parent[cur]
        cur = end
        while cur != start:
            cap[parent[cur]][cur] -= step
            cap[cur][parent[cur]] += step
            cur = parent[cur]
        remaining -= step
    return [[cap[n+j].get(i, 0) for i in range(n)] for j in range(m)]


def _mix_limits(plan, x, k):
    # For i units of the first recipe each material constrains
    # (a-b)*i <= stock-b*k. All arithmetic is integral, including ceilings.
    lo, hi = 0, k
    for have, a, b in zip(x, *plan.recipes):
        if a > b:
            hi = min(hi, (have-b*k)//(a-b))
        elif a < b:
            lo = max(lo, -((have-b*k)//(b-a)))
        elif k*a > have:
            return k+1, k
    return lo, hi


def _alt_max(plan, x):
    left, right = 0, sum(x)+1
    while left+1 < right:
        mid = (left+right)//2
        lo, hi = _mix_limits(plan, x, mid)
        if lo <= hi:
            left = mid
        else:
            right = mid
    return left


def maximum(plan, supply):
    x = plan.stock(supply)
    if plan.recipes:
        return _alt_max(plan, x)
    return min(sum(x[i] for i in ids)//cost for ids, cost in inequalities(plan))


def solve_plan(plan, supply):
    x = plan.stock(supply)
    if plan.slots:
        k, ids, cost, have = min(
            (v//cost, ids, cost, v) for ids, cost in inequalities(plan)
            for v in (sum(x[i] for i in ids),))
        matrix = _route(plan, x, k)
        proof = dict(kind="shortage", sources=[plan.names[i] for i in ids],
                     available=have, required=(k+1)*cost, per_unit=cost)
    else:
        k = _alt_max(plan, x)
        take, _ = _mix_limits(plan, x, k)
        matrix = [[v*c for v in row] for row, c in zip(plan.recipes, (take, k-take))]
        lo, hi = _mix_limits(plan, x, k+1)
        proof = dict(kind="incompatible_counts", counts=[take, k-take],
                     first_min=lo, first_max=hi)
    left = [v-sum(col) for v, col in zip(x, zip(*matrix))]
    result = dict(value=k, allocation=matrix, remaining=dict(zip(plan.names, left)),
                  proof=proof)
    if not verify(plan, supply, result):
        raise ArithmeticError("independent certificate check failed")
    return result


def verify(plan, supply, result):
    """Check feasibility and impossibility of one more without running the solver."""
    try:
        x = plan.stock(supply)
        k = result["value"]
        if not natural(k, sum(x)):
            return False
        rows, proof = result["allocation"], result["proof"]
        if type(rows) is not list or len(rows) != len(plan.slots or plan.recipes):
            return False
        for row in rows:
            if type(row) is not list or len(row) != len(x) or not all(
                    natural(v, MAX_UNITS) for v in row):
                return False
        if set(result["remaining"]) != set(plan.names):
            return False
        for i, name in enumerate(plan.names):
            left = result["remaining"][name]
            if not natural(left, x[i]) or left + sum(row[i] for row in rows) != x[i]:
                return False
        if plan.slots:
            for row, (mask, qty) in zip(rows, plan.slots):
                if sum(row) != k*qty or any(v and not mask & (1 << i) for i, v in enumerate(row)):
                    return False
            sources = proof["sources"]
            if type(sources) is not list or len(sources) != len(set(sources)) or not sources:
                return False
            if not set(sources) <= set(plan.names):
                return False
            forced = 0
            for mask, qty in plan.slots:
                if all(name in sources for i, name in enumerate(plan.names) if mask & (1 << i)):
                    forced += qty
            available = sum(supply[s] for s in sources)
            return (proof["kind"] == "shortage" and
                    all(type(proof[key]) is int for key in ("available","per_unit","required")) and
                    proof["available"] == available and proof["per_unit"] == forced and
                    proof["required"] == forced*(k+1) > available)
        counts = proof["counts"]
        if (proof["kind"] != "incompatible_counts" or type(counts) is not list or
                len(counts) != 2 or not all(natural(c, k) for c in counts) or sum(counts) != k):
            return False
        for row, recipe, c in zip(rows, plan.recipes, counts):
            if row != [need*c for need in recipe]:
                return False
        # Re-derive the range by finding feasible values per row via bisection.
        size = k+1
        lower, upper = 0, size
        for have, a, b in zip(x, *plan.recipes):
            if a == b:
                if size*a > have:
                    lower, upper = size+1, size
                    break
                continue
            expensive, cheap = max(a,b), min(a,b)
            if size*cheap > have:
                # No feasible choice. For the signed interval reported by the
                # solver, compare the exact edge inequality separately below.
                allowed = (have-size*cheap)//(expensive-cheap)
            else:
                yes, no = 0, size+1
                while yes+1 < no:
                    mid = (yes+no)//2
                    if mid*expensive+(size-mid)*cheap <= have:
                        yes = mid
                    else:
                        no = mid
                allowed = yes
            if a > b:
                upper = min(upper, allowed)
            else:
                lower = max(lower, size-allowed)
        return (type(proof["first_min"]) is int and type(proof["first_max"]) is int and
                proof["first_min"] == lower > upper == proof["first_max"])
    except (Hold, KeyError, TypeError, IndexError, AttributeError):
        return False

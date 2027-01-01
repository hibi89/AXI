"""Exact-solver checks against explicit enumeration, including invalid certificates."""
import itertools
import random
import unittest
from copy import deepcopy
from functools import lru_cache

from axi.zero_engine import Plan, Hold, solve_plan, maximum, verify


def reference(plan):
    """Enumerate all ways to make one unit. No subset bounds or flow."""
    n = len(plan.names)
    costs = set(plan.recipes) or {(0,)*n}
    for mask, qty in plan.slots:
        for _ in range(qty):
            costs = {tuple(v+int(k==i) for k,v in enumerate(row))
                     for row in costs for i in range(n) if mask & (1 << i)}

    @lru_cache(None)
    def best(values):
        options = [tuple(v-u for v,u in zip(values, row)) for row in costs]
        return max((1+best(x) for x in options if min(x)>=0), default=0)
    return best


class CapacityTests(unittest.TestCase):
    def test_exhaustive(self):
        rng = random.Random(8013)
        self.checked = 0
        for n in range(1,5):
            names = tuple("abcd"[:n])
            for _ in range(10):
                slots = tuple((rng.randrange(1, 1<<n), rng.randrange(1,4))
                              for _ in range(rng.randrange(1,5)))
                recipes = tuple(tuple(rng.randrange(4) for _ in range(n)) for _ in range(2))
                for plan in (Plan(names, slots), Plan(names,recipes=tuple(
                        row if any(row) else (1,)*n for row in recipes))):
                    oracle = reference(plan)
                    for x in itertools.product(range(5), repeat=n):
                        supply = dict(zip(names,x))
                        result = solve_plan(plan,supply)
                        self.assertTrue(verify(plan,supply,result))
                        self.assertEqual(result["value"],oracle(x),(plan,x))
                        self.assertEqual(maximum(plan,supply),oracle(x))
                        self.checked += 1
        self.assertEqual(self.checked,15600)

    def test_reroute(self):
        p = Plan(("a","b","c"), ((3,1),(1,1),(6,1)))
        s = dict(a=3,b=3,c=3)
        self.assertEqual(solve_plan(p,s)["allocation"], [[0,3,0],[3,0,0],[0,0,3]])

    def test_certificate_corruption(self):
        for p in (Plan(("a","b"),((1,1),(2,1),(3,1))),
                  Plan(("a","b"),recipes=((2,1),(1,2)))):
            s = dict(a=12,b=13)
            r = solve_plan(p,s)
            for path in (("value",),("allocation",0,0),("remaining","a"),
                         ("proof","available" if p.slots else "first_min")):
                bad=deepcopy(r)
                row=bad
                for key in path[:-1]:
                    row=row[key]
                row[path[-1]]+=1
                self.assertFalse(verify(p,s,bad))
            self.assertFalse(verify(p,s,{}))

    def test_limits(self):
        for amount in (True,None,-1,10**12+1,1.0,"4"):
            with self.assertRaises(Hold):
                solve_plan(Plan(("x",),((1,1),)),dict(x=amount))
        for rows in ((), ((0,1),), ((2,1),), ((1,0),)):
            with self.assertRaises(Hold):
                Plan(("x",),rows)
        names=tuple("abcdefgh")
        large=Plan(names,((255,1),))
        self.assertEqual(solve_plan(large,dict.fromkeys(names,10**12))["value"],8*10**12)
        mix=Plan(names,recipes=((1,)+(0,)*7,(0,1)+(0,)*6))
        self.assertEqual(solve_plan(mix,dict.fromkeys(names,10**12))["value"],2*10**12)

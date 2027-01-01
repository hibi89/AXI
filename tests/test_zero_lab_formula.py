"""Model-free reproduction, refutation and safe local formula handling."""
import unittest
from random import Random
from axi.zero import EXAMPLES,answer,explain
from axi.zero_engine import Plan,maximum
from axi.zero_lab import compact_bounds,symbols,run_lab

class Counterexamples(unittest.TestCase):
    def test_old_4b_program(self):
        old="sum([min(a, b), (a + b) // 2])"
        batch=answer(EXAMPLES[0],formulas=[old,old,"min(a,b,(a+b)//3)"])
        lab=batch["lab"]
        self.assertEqual(lab["microcases"],121)
        self.assertEqual(lab["replacement"],"min(a, b, (a + b) // 3)")
        self.assertEqual(lab["predictions"][0]["errors"],118)
        self.assertEqual(lab["predictions"][1],lab["predictions"][0])
        self.assertEqual(lab["predictions"][2]["status"],"consistent_on_samples")
        self.assertIn("반례",explain(batch))

    def test_current_right_general_wrong(self):
        lab=answer(EXAMPLES[0],formulas=["5"])["lab"]
        self.assertEqual(lab["predictions"][0]["predicted"],5)
        self.assertEqual(lab["predictions"][0]["status"],"refuted")

    def test_limits(self):
        bad=["__import__('os')","a.real","a[0]","[1]*a","min(x, b)","2**64"]
        r=answer(EXAMPLES[2],formulas=bad)
        self.assertEqual(r["value"],6)
        self.assertTrue(all(v["status"]=="invalid" for v in r["lab"]["predictions"]))
        p=Plan(("x","y"),((3,10**6),))
        r=run_lab(p,dict(x=0,y=1),["a // 0"])
        self.assertEqual(r["microcases"],0)
        self.assertEqual(r["predictions"][0]["status"],"refuted")

    def test_formula_reduction(self):
        rng=Random(1984)
        for n in range(1,9):
            for _ in range(18):
                p=Plan(tuple("abcdefgh"[:n]),tuple((rng.randrange(1,1<<n),rng.randrange(1,9))
                       for _ in range(rng.randrange(1,14))))
                rows=list(compact_bounds(p))
                for rep in range(10):
                    x=[rng.randrange(260) for _ in range(n)]
                    self.assertEqual(min(sum(x[i] for i in ids)//cost for ids,cost in rows),
                                     maximum(p,dict(zip(p.names,x))))

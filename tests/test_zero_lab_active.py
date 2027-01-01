"""Probe-only reconstruction and stress tests for each supported additive system."""
import unittest
from itertools import product
from random import Random
from axi.zero_active import membership,minima,recover,learn,predict,OutsideBudget
from axi.zero_engine import Plan,maximum
from axi.zero_lab import micro_world
from axi.zero import answer,EXAMPLES


class Reconstruction(unittest.TestCase):
    def test_no_contract(self):
        calls=[]
        def ask(x):
            calls.append(x)
            a,b=x
            return a>=2 and b>=4 or a>=6 and b>=1
        r=recover(2,ask)
        self.assertEqual(r["rows"],[[2,4],[6,1]])
        self.assertEqual(r["queries"],len(set(calls)))
        self.assertLessEqual(max(max(x) for x in calls),12)
        for a,b in product(range(28),repeat=2):
            self.assertEqual(predict(r,(a,b)),max(i+j for i in range(15) for j in range(5)
                 if 2*i+6*j<=a and 4*i+j<=b))

    def test_flexible(self):
        rng=Random(3709)
        for n in range(1,5):
            names=tuple("abcd"[:n])
            for _ in range(18):
                slots=tuple((rng.randint(1,(1<<n)-1),rng.randint(1,2)) for _ in range(4))
                p=Plan(names,slots)
                sim=micro_world(p)
                if sim is None:
                    continue
                model=learn(p,sim)
                self.assertIsNotNone(model)
                for i in range(22):
                    x=tuple(rng.randrange(10**12) for _ in names)
                    self.assertEqual(predict(model,x),maximum(p,dict(zip(names,x))))

    def test_fail_closed(self):
        self.assertIsNone(recover(5,lambda x:True))
        self.assertIsNone(recover(2,lambda x:False))
        self.assertIsNone(recover(2,lambda x:1))
        self.assertIsNone(recover(2,lambda x:True))
        for q in EXAMPLES:
            self.assertTrue(answer(q,lab=True)["lab"]["active"])

    def test_minimum_cover(self):
        p=Plan(("a","b","c"),((3,2),(6,2),(7,1)))
        vectors,calls=minima(3,membership(p))
        exhaustive=[x for x in product(range(6),repeat=3) if sum(x)==5 and membership(p)(x)]
        self.assertEqual(vectors,exhaustive)

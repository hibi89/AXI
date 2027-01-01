"""No rule name, answer formula or evaluator passed to discovery."""
import unittest
from axi.zero import answer,EXAMPLES
from axi.zero_counts import EXAMPLES as COUNTS
from axi.zero_induce import discover
from axi.zero_lab import compile_trial


class Induction(unittest.TestCase):
    def test_hidden_example(self):
        raw=[((a,b),min(a,b,(a+b)//3)) for a in range(11) for b in range(11)]
        r=discover(raw,compile_trial)
        self.assertEqual(r["method"],"projection")
        apply=compile_trial(r["formula"],2)
        for a in range(11,40):
            for b in (0,1,12,37,63,110):
                self.assertEqual(apply((a,b)),min(a,b,(a+b)//3))
        self.assertEqual(answer(EXAMPLES[0],lab=True)["lab"]["induced"]["formula"],r["formula"])

    def test_validation_never_used_as_training(self):
        rows=[((a,b),a+b) for a in range(6) for b in range(8)]
        self.assertTrue(discover(rows,compile_trial)["formula"])
        rows[2]=(rows[2][0],999)
        rejected=discover(rows,compile_trial)
        self.assertEqual(rejected["status"],"validation_rejected")
        self.assertIsNone(rejected["formula"])
        self.assertEqual(discover(rows[:5],compile_trial)["status"],"insufficient")

    def test_discrete(self):
        for q in COUNTS:
            r=answer(q,lab=True)
            with self.subTest(q=q):
                self.assertEqual(r["lab"]["induced"]["status"],"validated_samples")
                self.assertTrue(r["lab"]["induced"]["formula"])

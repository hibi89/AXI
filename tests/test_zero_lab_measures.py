"""Regression for accidental partial interpretation and unit preservation."""
import unittest
from axi.zero import answer,verify_answer,explain


class Semantics(unittest.TestCase):
    def test_measurements(self):
        q="재고: 꽃 14송이와 잎 6장. 다발당 꽃 3송이, 잎 1장"
        r=answer(q)
        self.assertEqual(r["value"],4)
        self.assertIn("3송이",explain(r))
        self.assertIn("1장",explain(r))
        self.assertTrue(verify_answer(q,r))
        r["units"]["꽃"]="장"
        self.assertFalse(verify_answer(q,r))

    def test_reject_unstated_conditions(self):
        for q in ["재고: 사과 10개, 우유 6병. 세트당 아무거나 2",
                  "재고: 사과 10개, 우유 6병. 세트당 사과/우유 2",
                  "재고: 사과 10개, 예약 배 4개. 세트당 각 1개씩",
                  "재고: 사과 10개, 불량 배 4개. 세트당 각 1개씩",
                  "재고: 사과 10개, 배 4개. 세트당 (사과/배 1개",
                  "Stock: 10 pens and 6 broken rulers. Per kit: one of each type."]:
            self.assertEqual(answer(q)["status"],"HOLD",q)

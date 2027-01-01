"""Other count families must pass direct simulation and reject inconsistent records."""
from copy import deepcopy
import unittest
from unittest.mock import Mock
from axi.zero_counts import RULES,EXAMPLES,parse_count,small_counts,solve_count
from axi.zero import answer,verify_answer,explain


class FiniteCounts(unittest.TestCase):
    def test_each_rule(self):
        for key,q,v in zip(RULES,EXAMPLES,[5,2,4,9,4,2,8,11],strict=True):
            with self.subTest(key=key):
                p,stock,u=parse_count(q)
                self.assertEqual(key,p.kind)
                r=answer(q,[v+1,v+1],formulas=[p.rule["formula"],"a+b","b+a"])
                self.assertEqual(r["value"],v)
                self.assertEqual(r["lab"]["predictions"][0]["errors"],0)
                self.assertTrue(verify_answer(q,r))
                self.assertTrue(r["lab"]["shared"])
                self.assertIn(r["contract"]["title"],explain(r))
                self.assertIn("공통 오답",explain(r))
                changed=deepcopy(r)
                changed["value"]+=1
                self.assertFalse(verify_answer(q,changed))
                for name in r["proof"]:
                    changed=deepcopy(r)
                    changed["proof"][name]=True
                    self.assertFalse(verify_answer(q,changed))
                for x,expected in small_counts(p):
                    out=solve_count(p,dict(zip(p.names,x)))
                    self.assertEqual(out["value"],expected)

    def test_other_text(self):
        pairs=[
            ("Pack 0 items into boxes of 6. How many boxes are needed?",0),
            ("Pack 10 items into boxes of 5. Count unused places in the last box.",0),
            ("Pack 15 parts into boxes of 8. We have 9 boxes. How many more boxes are needed?",0),
            ("Straight path of length 12 m needs posts at both ends. Maximum gap 4 m. Minimum posts?",4),
            ("Start with 2 units. Each cycle spends 3 then recovers 2. How many complete cycles?",0),
            ("Two alarms ring every 2 and 3 seconds. Excluding zero through second 12, count seconds when both alarms ring.",2),
            ("Two bells ring every 5 and 5 seconds. Excluding zero through second 15, count seconds when exactly one bell rings.",0),
            ("Two signals flash every 2 and 3 seconds. Exclude zero through second 12. Count seconds when at least one signal flashes.",8),
            ("충전량 1000000000000에서 한 번에 2를 쓰고 매번 1을 회복하면 최대 몇 번 가능해?",999999999999),
            ("두 신호가 999999999999초와 999999999998초마다 울려. 0초를 제외하고 1000000000000초까지 둘 다 울리는 횟수는?",0),
            ("두 신호가 1초와 1초마다 울려. 0초를 제외하고 1000000000000초까지 한쪽만 울리는 횟수는?",0)]
        for q,v in pairs:
            with self.subTest(q=q):
                r=answer(q)
                self.assertEqual(r.get("value"),v,r)
                self.assertTrue(verify_answer(q,r))

    def test_no_unsupported_semantics(self):
        cases=["Pack 10 items into boxes of 0. How many boxes are needed?",
               "충전량 20에서 한 번에 3을 쓰고 매번 3을 돌려받으면 최대 몇 번 가능해?",
               "두 신호가 4초와 6초마다 울려. 0초를 포함하고 24초까지 둘 다 울리는 횟수는?",
               "길이 53m인 원형 길 양 끝에 기둥을 세우고 간격은 최대 7m야. 최소 몇 개가 필요해?",
               "길이 0m인 길 양 끝에 기둥을 세우고 간격은 최대 7m야. 최소 몇 개가 필요해?",
               "Two signals flash every 2 and 3 seconds. Excluding zero through second 12, count seconds when both flash, starting at 6."]
        for q in cases:
            self.assertEqual(answer(q)["status"],"HOLD",q)

    def test_model_same_boundary(self):
        model=Mock()
        model.generate.return_value={"expression":"c // lcm(a,b) + 1"}
        r=answer(EXAMPLES[5],challenge_model=model)
        self.assertEqual(r["lab"]["shared"]["candidates"],[1,2,3])
        self.assertEqual(r["lab"]["unanimous_cases"],r["lab"]["tested"])
        self.assertEqual(r["value"],2)

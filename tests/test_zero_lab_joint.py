"""Several untrusted proposals may share one failure. Success never promotes a record."""
import unittest
from unittest.mock import Mock
from axi.zero import answer,EXAMPLES,verify_answer,explain
from axi.zero_engine import verify
from axi.zero_lang import extract


class SharedError(unittest.TestCase):
    def test_shared(self):
        q=EXAMPLES[0]
        old="sum([min(a,b),(a+b)//2])"
        r=answer(q,formulas=[old,"(b+a)//2+min(b,a)","min(a,b,(a+b)//3)"])
        batch=r["lab"]
        self.assertEqual((batch["shared_cases"],batch["unanimous_cases"]),(118,0))
        joint=batch["shared"]
        self.assertEqual(joint["candidates"],[1,2])
        self.assertTrue(verify(extract(q)[0],joint["stock"],dict(joint,value=joint["actual"])))
        self.assertIn("공통 오답",explain(r))
        self.assertTrue(verify_answer(q,r))

    def test_actual_caller(self):
        local=Mock()
        local.generate.side_effect=[{"expression":s} for s in ("a+b","b+a","(a+b)//1")]
        q=EXAMPLES[0]
        r=answer(q,challenge_model=local)
        self.assertEqual(local.generate.call_count,3)
        for request in local.generate.call_args_list:
            self.assertNotIn("8개",request.args[0])
            self.assertNotIn("7개",request.args[0])
            self.assertIn("구슬 1개",request.args[0])
        self.assertEqual(r["audit"]["challenges"],["received"]*3)
        self.assertEqual(r["lab"]["unanimous_cases"],120)
        self.assertEqual(r["value"],5)
        self.assertTrue(verify_answer(q,r))
        self.assertIsNone(answer(q,formulas=["0","1","2"])["lab"]["shared"])

    def test_invalid(self):
        local=Mock()
        local.generate.side_effect=[{"expression":"__import__('os')"},{"value":99},TimeoutError()]
        r=answer(EXAMPLES[2],challenge_model=local)
        self.assertEqual(r["audit"]["challenges"],["received","invalid","unavailable"])
        self.assertIsNone(r["lab"]["shared"])
        self.assertEqual(r["value"],6)
        local.reset_mock()
        self.assertEqual(answer("알아서해",challenge_model=local)["status"],"HOLD")
        local.generate.assert_not_called()

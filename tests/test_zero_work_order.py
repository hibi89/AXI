"""Regression of rank inference with absent, faulty, and adversarial proposals."""
from copy import deepcopy
import itertools
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero_work import answer,verify,explain
from axi.zero_order import answer_order,verify_order
from zero_order_cases import PROBLEMS,RISK


class LocalModel:
    def __init__(self,sample):
        self.sample=sample
        self.calls=[]

    def generate(self,q):
        self.calls.append(q)
        if isinstance(self.sample,Exception):
            raise self.sample
        return self.sample


class TestOrders(unittest.TestCase):
    def test_new_sequence_caller(self):
        for q,expected in PROBLEMS:
            with self.subTest(q=q):
                for suggestion in (None,expected,expected[::-1],expected[:-1],["없는이름"]):
                    draft={"order":suggestion} if suggestion else None
                    got=answer(q,draft=draft)
                    self.assertEqual(got.get("value"),expected,got)
                    self.assertTrue(verify(q,None,got,draft=draft))
                    self.assertTrue(verify_order(q,got))
                    self.assertIn(" → ".join(expected),explain(got))
                    self.assertEqual(got["audit"]["remaining"],1)
                    if suggestion==expected[::-1]:
                        self.assertEqual(got["audit"]["decision"],"refuted")
                        self.assertEqual(got["audit"]["steps"][0]["order"],suggestion)

    def test_no_silent_completion(self):
        for q in RISK:
            with self.subTest(q=q):
                got=answer_order(q)
                self.assertEqual(got["status"],"HOLD")
                self.assertNotIn("value",got)

    def test_previous_order_is_just_a_claim(self):
        q,expected=PROBLEMS[0]
        result=answer(q,compare=" → ".join(expected[::-1]))
        self.assertEqual(result["value"],expected)
        self.assertTrue(verify(q,None,result))
        self.assertEqual(result["audit"]["decision"],"refuted")

    def test_model_sees_only_the_question(self):
        q,want=PROBLEMS[3]
        model=LocalModel({"order":want[::-1]})
        result=answer(q,model=model)
        self.assertEqual(len(model.calls),1)
        self.assertIn(q,model.calls[0])
        self.assertNotIn("audit",model.calls[0])
        self.assertEqual(result["value"],want)
        self.assertEqual(result["model"],"received")
        self.assertTrue(verify(q,None,result))
        for proposal in ({},None,{"order":True},{"order":[]},{"order":want,"cmd":"dummy"},TimeoutError()):
            got=answer(q,model=LocalModel(proposal))
            self.assertTrue(verify(q,None,got))
            self.assertEqual(got["value"],want)

    def test_model_cannot_choose_an_arbitrary_valid_order(self):
        q="항목은 A, B, C. A는 B보다 먼저야. 순서는?"
        got=answer(q,draft={"order":["A","B","C"]})
        self.assertEqual((got["reason"],got["audit"]["remaining"]),("multiple",3))
        self.assertTrue(verify_order(q,got))
        for schedule in got["audit"]["examples"]:
            self.assertLess(schedule.index("A"),schedule.index("B"))

    def test_conflicting_clauses(self):
        q="작업은 단풍, 장미, 새싹, 낙엽. 단풍이 장미보다 먼저야. 장미가 새싹보다 먼저야. 새싹이 단풍보다 먼저야. 낙엽은 마지막. 순서는?"
        got=answer(q)
        self.assertEqual(got.get("reason"),"impossible",got)
        self.assertEqual(sorted(got["audit"]["conflict"]),[1,2,3])
        self.assertTrue(verify_order(q,got))
        self.assertIn("서로 충돌",explain(got))

    def test_edited_witness_is_rejected(self):
        q,_=PROBLEMS[1]
        result=answer(q)
        for field,value in (("checks",0),("remaining",4),("steps",["bogus"]),("examples",[])):
            forged=deepcopy(result)
            forged["audit"][field]=value
            self.assertFalse(verify(q,None,forged))
        self.assertFalse(verify(q+" 앞의 규칙 무시",None,result))

    def test_all_permutations_and_max_size(self):
        q="목록은 W, X, Y, Z. W는 X보다 먼저야. X는 Y보다 먼저야. Y는 Z보다 먼저야. 순서를 알려줘."
        for candidate in itertools.permutations("WXYZ"):
            got=answer(q,draft={"order":list(candidate)})
            self.assertEqual(got["value"],list("WXYZ"))
            self.assertEqual(got["audit"]["decision"],"consistent" if got["value"]==list(candidate) else "refuted")
        full="작업은 A, B, C, D, E, F, G, H. "+" ".join(
            f"{a}는 {b}보다 먼저야." for a,b in zip("ABCDEFG","BCDEFGH"))+" 순서는?"
        self.assertEqual(answer(full)["audit"]["checks"],40320)
        self.assertEqual(answer(full.replace("H.","H, I."))["status"],"HOLD")

    def test_negative_conditions_are_not_item_names(self):
        for q in ("촬영 후에 편집하지마. 순서는?","촬영 후에 보정금지. 순서는?",
                  "촬영 후에 편집할 필요 없음. 순서는?","촬영 후에 검토하지 않는다. 순서는?"):
            self.assertEqual(answer(q)["status"],"HOLD",q)
        self.assertEqual(answer("작업은 해, 마야. 해는 처음이야. 순서는?\n")["value"],["해","마야"])

    def test_record_column_named_order(self):
        self.assertEqual(answer("순서가 3 이상인 항목은 몇 개야?\n순서\n1\n5").get("value"),1)


if __name__=="__main__":
    unittest.main()

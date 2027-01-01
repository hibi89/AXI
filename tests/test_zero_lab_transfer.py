"""Transfer learned structure, without persisting or approving a plan."""
import unittest
from axi.zero import verify_answer
from unittest.mock import Mock
from axi.zero import EXAMPLES,answer,explain,parse_question,check_series
from axi.zero_counts import EXAMPLES as COUNTS


class Transfer(unittest.TestCase):
    def test_learned_proposals(self):
        for q,rows,expected,method in [
            (EXAMPLES[0],["1,1","15, 15",(8,7)],[0,10,5],"reconstructed"),
            (EXAMPLES[2],["8,11,5","0,4,3"],[6,0],"reconstructed"),
            (COUNTS[4],["20,6,2","1,5,2","24,3,2"],[4,0,22],"induced"),
            (COUNTS[6],["4,6,24","5,15,30"],[8,6],"induced")]:
            with self.subTest(q=q):
                result=answer(q,vary=rows)
                self.assertEqual([x["value"] for x in result["variations"]],expected)
                self.assertTrue(all(x["method"]==method for x in result["variations"]))
                self.assertIn("수량만",explain(result))

    def test_reverify_batch(self):
        for q,rows in ((EXAMPLES[0],["5,4","6,6"]),(COUNTS[4],["20,5,1","22,7,2"])):
            r=answer(q,vary=rows)
            self.assertTrue(verify_answer(q,r))
            r["variations"][1]["value"]+=1
            self.assertFalse(verify_answer(q,r))
        local=Mock()
        self.assertEqual(answer(EXAMPLES[0],model=local,challenge_model=local)["status"],"HOLD")
        self.assertEqual(answer(EXAMPLES[0],formulas=["1"]*7,model=local)["status"],"HOLD")
        local.generate.assert_not_called()

    def test_bad_batch(self):
        model=Mock()
        for rows in [[(1,True)],["12,13,14"],["4,"],["1,-4"],["0,2"]*33,["1,2","xxx"]]:
            self.assertEqual(answer(EXAMPLES[0],vary=rows,model=model)["status"],"HOLD")
        self.assertEqual(answer(COUNTS[4],vary=["1,1,1"],model=model)["status"],"HOLD")
        model.generate.assert_not_called()

    def test_reject_drift(self):
        q=EXAMPLES[0]
        plan,_,_=parse_question(q)
        lab=answer(q,lab=True)["lab"]
        lab["active"]["rows"]=[[1,1]]
        r=check_series(plan,lab,[(20,10)])[0]
        self.assertEqual((r["method"],r["value"]),("rejected",10))

    def test_transfer_ignores_model_after_learning(self):
        local=Mock()
        local.generate.return_value={"expression":"99"}
        r=answer(EXAMPLES[0],challenge_model=local,vary=["1,1","6,8","14,17"])
        self.assertEqual(local.generate.call_count,3)
        self.assertEqual([v["value"] for v in r["variations"]],[0,4,10])

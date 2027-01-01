"""Exercise multi-step problems with no connection to any model service."""
from copy import deepcopy
from itertools import product
import unittest
from unittest.mock import Mock

from axi.zero import answer,verify_answer,explain
from axi.zero_process import RULES,scalar,check_step,independent,line_points,infer_line


class Processes(unittest.TestCase):
    def test_content(self):
        expected={"wait":6,"pages":5,"growth":121,"shift":16,"dial":3,"play":5,"tank":3,"stairs":9,"flow":3}
        for op,r in RULES.items():
            q=r["example"]
            with self.subTest(op=op):
                out=answer(q,formulas=["a+1","1+a","a*0+1"])
                self.assertEqual(out.get("value"),expected[op],out.get("message"))
                self.assertTrue(verify_answer(q,out))
                self.assertIn("계산 근거",explain(out))
                self.assertTrue(out["lab"]["shared"])
                self.assertIn("공통 오답",explain(out))
                for key in out["proof"]:
                    bad=deepcopy(out)
                    bad["proof"][key]+=1
                    self.assertFalse(verify_answer(q,bad))
                self.assertFalse(verify_answer(q,{**out,"value":True}))
                self.assertFalse(verify_answer(q,{**out,"proof":{**out["proof"],"x":123}}))

    def test_equivalent_english(self):
        for q,k in [
            ("Arrival 12 minutes, departures every 4 minutes from zero, boarding at arrival allowed, waiting time",0),
            ("Show 0 pictures, 7 per screen, repeat the last picture on the next screen, minimum screens",0),
            ("Through day 3 from one recipient on day one, each reaches 1 new people once on the next day, total recipients",3),
            ("First 18 days, repeat 2 days on and 3 days off, start on duty, work days",8),
            ("Advance 5 steps, 2 positions from zero, start at 1, final circular position",0),
            ("1 players, single elimination, one bye if odd, rounds to one winner",0),
            ("Start 2 units, remove up to 4 then add 6 each day, level after 3 days",10),
            ("6 stairs, move 1 or 2 steps, ordered ways to reach the top exactly",13)]:
            self.assertEqual(answer(q).get("value"),k,q)

    def test_range(self):
        m=Mock()
        for q in ["흐름: 7 | 화면 4 4", "흐름: 8 | 대진 1", "흐름: 3 | 회전 4 4",
                  "흐름: 5 | 대기 0", "흐름: 2 | 포장 3 |", "흐름: 12 | 보충 2 1 1201",
                  "흐름: 3 | 포장 2 | 예약 2", "흐름: 30 | 포장 4, 남은 것 제외",
                  "흐름: 8"+" | 포장 4"*7, "흐름: 1 | 보충 0 0 2", "흐름: 4 | 대기 5 6",
                  "계단 60칸, 한 번에 1칸 또는 4칸, 정확히 오르는 순서 수",
                  "사진 9장, 화면당 1장, 한 장씩 겹침, 최소 화면 수",
                  "시작 4개, 매일 최대 1개 차감 후 2개 보충, 10001일 뒤 잔량",
                  "15일 동안, 첫날 1명, 다음 날 한 번만 10명씩 전달, 누적 수신자",
                  RULES["dial"]["example"]+"에서 한 번 더 이동"]:
            with self.subTest(q=q):
                self.assertEqual(answer(q,challenge_model=m)["status"],"HOLD")
        m.generate.assert_not_called()

    def test_boundaries(self):
        for op,x in [("play",(10**12,)),("growth",(36,2)),("stairs",(55,2)),("pages",(10**12,10**12)),
                     ("wait",(1,10**12)),("shift",(10**12,1,999999999999)),
                     ("tank",(0,1,100000000,10000)),("dial",(10**12,10**12,999999999999))]:
            y=scalar(op,x)
            self.assertEqual(y,independent(op,x,()))
            self.assertTrue(check_step(op,x,y))
            self.assertFalse(check_step(op,x,y+1))
        for x in product(range(6),range(1,6),range(6),range(6)):
            self.assertEqual(scalar("tank",x),independent("tank",x,()))

    def test_flow_series(self):
        q="흐름: 289 | 포장 3 | 포장 2"
        rows=[(n,) for n in (0,1,6,7,49,611,10**12)]
        out=answer(q,vary=rows,formulas=["a//6","a//3//2"])
        self.assertEqual(out["lab"]["sequence"]["period"],6)
        self.assertTrue(out["lab"]["shared"])
        self.assertEqual(out["lab"]["shared"]["actual"],1)
        self.assertTrue(verify_answer(q,out))
        self.assertTrue(all(r["method"]=="periodic" for r in out["variations"]))
        self.assertEqual([r["value"] for r in out["variations"]],[(a+5)//6 for a, in rows])
        self.assertFalse(verify_answer(q.replace("포장 3","포장 4"),out))
        self.assertFalse(verify_answer(q.replace("포장 3 | 포장 2","포장 2 | 포장 3"),out))
        out["variations"][-1]["proof"]["2단계 포장 입력"]+=1
        self.assertFalse(verify_answer(q,out))

    def test_rejected_negative_prediction_is_evidence(self):
        r=answer("흐름: 5 | 대기 82",lab=True)
        self.assertEqual(r["lab"]["sequence"],dict(status="rejected",at=83,predicted=-1,actual=81))
        self.assertEqual(r["value"],77)

    def test_false_period(self):
        self.assertEqual(infer_line([((i,),int(i>=95)) for i in line_points()])["status"],"rejected")
        q="흐름: 5 | 포장 75"
        out=answer(q,vary=["76","150"])
        self.assertEqual(out["lab"]["sequence"]["status"],"rejected")
        self.assertEqual([r["value"] for r in out["variations"]],[2,2])
        # A late jump can elude the finite samples. Check even a seemingly valid model.
        out=answer("흐름: 20 | 포장 1000000 | 포장 5000",vary=[(5000000001,)])
        self.assertEqual(out["variations"][0]["method"],"rejected")
        self.assertEqual(out["variations"][0]["value"],2)
        self.assertTrue(verify_answer("흐름: 20 | 포장 1000000 | 포장 5000",out))

    def test_late_shared_boundary(self):
        q="흐름: 19 | 포장 13 | 대기 38 | 포장 52 | 화면 24 0"
        out=answer(q,formulas=["min(1,a)","a-max(0,a-1)"],vary=[[481],[482],[494],[495]])
        lab=out["lab"]
        self.assertEqual([r["value"] for r in out["variations"]],[1,0,0,1])
        self.assertEqual(lab["shared"]["stock"],{"시작 수량":482})
        self.assertEqual(lab["shared"]["actual"],0)
        self.assertEqual(lab["sequence"],dict(status="rejected",at=482,predicted=1,actual=0))
        self.assertTrue(verify_answer(q,out))

    def test_preimage_endpoints(self):
        from axi.zero_process import preimage
        for op,p in [("pack",(13,)),("pages",(17,4)),("shift",(3,2)),
                     ("wait",(10,)),("dial",(5,3)),("tank",(3,5,8)),
                     ("tank",(7,4,5)),("play",(3,))]:
            for k in range(15):
                for high in (False,True):
                    n=preimage(op,p,k,high)
                    if n is not None:
                        self.assertEqual(scalar(op,(n,*p)),k,(op,p,k,n))

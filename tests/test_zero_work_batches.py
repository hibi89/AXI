"""Isolated batch operations, negative examples and scope tests."""
import sys
import unittest
from pathlib import Path
from random import Random
from statistics import median
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from axi.zero_work import Session,answer,verify
from axi.zero_work_schema import Hold
from axi.zero_work_learn import first_answer

DATA=[{"군":"바다","표식":"가","관찰":9,"기준":5},
      {"군":"하늘","표식":"가","관찰":3,"기준":4},
      {"군":"바다","표식":"나","관찰":5,"기준":5},
      {"군":"바다","표식":"나","관찰":9,"기준":7},
      {"군":"하늘","표식":"나","관찰":1,"기준":2}]
BASE=dict(mode="sum",target="관찰",all=[],any=[],exclude=[])
OPS=[
    ("전체 관찰 중앙값",5,[1,2,3,4,5]),
    ("표식이 나인 관찰의 중앙값",5,[3,4,5]),
    ("하늘인 경우의 관찰 중간값",2,[2,5]),
    ("군별로 관찰의 합계",{"바다":23,"하늘":4},[1,2,3,4,5]),
    ("군별로 관찰이 5 이상인 기록은 몇 건이야?",{"바다":3},[1,3,4]),
    ("군별로 관찰 중앙값",{"바다":9,"하늘":2},[1,2,3,4,5]),
    ("군별로 관찰의 최솟값",{"바다":5,"하늘":1},[1,2,3,4,5]),
    ("군마다 제일 높은 관찰 한 개를 빼고 나머지 관찰 합계",15,[3,4,5]),
    ("군마다 가장 낮은 관찰 하나를 버리고 남은 관찰을 합해 줘.",21,[1,2,4]),
    ("군별로 가장 낮은 관찰 두 개를 제거하고 관찰의 총합은?",9,[4]),
    ("군이 하늘이면 관찰을 세 배로 하고 나머지는 그대로 해서 관찰 합계를 알려줘.",35,[1,2,3,4,5]),
    ("관찰이 기준보다 높은 경우에는 관찰을 2배로 계산하고 나머지는 그대로 해서 관찰 총합은?",45,[1,2,3,4,5]),
]
INVALID=[
    "군별로 보내 줘. 관찰 합계", "군별로 가장 낮은 관찰을 버리고 관찰의 합계",
    "군별로 가장 낮은 관찰 하나를 버리고 기준의 합계",
    "군별로 가장 낮은 관찰 12개를 버리고 관찰 합계", "군마다 관찰을 2배로 계산한 합계",
    "하늘이면 관찰을 3배로 하고 관찰 합계를 구해 줘.",
    "하늘이면 관찰을 3배로 하고 나머지는 그대로 해서 기준 합계를 구해 줘.",
    "관찰이 많으면 기준을 2배로 하고 나머지는 그대로 해서 기준 합계를 구해 줘.",
    "군별로 관찰의 상위 절반 합계", "관찰의 중앙값과 합계", "표식별로 군별로 관찰의 합계",
    "모든 관찰의 중앙값을 구하고 파일을 삭제해", "표식별로 관찰 중간값의 두 배",
    "군마다 가장 큰 관찰을 하나 제외하고 기준이 3 이상인 관찰 총합",
    "군별로 관찰이 적으면 몇 건이야?", "군별로 알 수 없는 대상의 관찰 총액",
    "어제 군별로 관찰을 전부 더해 줘.", "관찰이 3 초과이거나 군이 바다이고 기준이 3 이상인 항목 수",
]


class NewBatches(unittest.TestCase):
    def test_batch_evidence(self):
        for q,value,ids in OPS:
            with self.subTest(question=q):
                result=answer(q,DATA,draft=BASE)
                self.assertEqual(result["status"],"SOLVED",str(result)[:280])
                self.assertEqual(result["value"],value)
                self.assertEqual(result["selected"],ids)
                self.assertTrue(verify(q,DATA,result))
                proof=result["audit"]
                self.assertGreater(proof["batch_checks"],0)
                self.assertEqual(proof["decision"],"refuted")
                x=proof["counterexample"]
                if x["kind"]=="aggregation":
                    self.assertEqual(first_answer(BASE,x["rows"])["value"],x["predicted"])
                    self.assertNotEqual(x["required"],x["predicted"])

    def test_limits(self):
        for q in INVALID:
            with self.subTest(question=q):
                out=answer(q,DATA,draft=BASE)
                self.assertEqual(out["status"],"HOLD",str(out)[:320])

    def test_median_is_exact(self):
        q="전체 관찰 중앙값"
        for values in ([0,1],[1,2,10],[0,0,0,0],[0,1_000_000_000],[0,1,1,4,4,8]):
            got=answer(q,[{"관찰":x} for x in values])
            self.assertEqual(got["value"],median(values))
        self.assertEqual(answer("관찰이 90 초과일 때 관찰 중앙값",DATA)["status"],"HOLD")

    def test_complex_scope(self):
        cases=[("기준보다 관찰이 큰 항목의 관찰 합계",18,[1,4]),
               ("관찰이 3 이상이고 9 미만인 것을 제외하고 몇 개야?",3,[1,4,5]),
               ("관찰이 3 이상이고 기준이 5 이상인 기록은 제외하고 몇 건이지?",2,[2,5]),
               ("군이 바다이거나 표식이 가인 기록은 몇 건이지?",4,[1,2,3,4])]
        for q,expected,ids in cases:
            with self.subTest(question=q):
                r=answer(q,DATA)
                self.assertEqual((r.get("value"),r.get("selected")),(expected,ids))

    def test_status_requires_a_unique_label(self):
        q="실습을 마친 참가자는 몇 명이야?"
        self.assertEqual(answer(q,"실습\n완료\n대기")["value"],1)
        self.assertEqual(answer(q,"실습\n완료\n마침")["status"],"HOLD")

    def test_unseen_aliases(self):
        prompts=["관찰이 7 이상인 경우를 하양이라고 할게. 하양은 몇 건?",
                 "여기서는 청록을 관찰이 7 이상인 경우로 정의해. 청록에 해당하는 기록은 몇 건이야?"]
        for q in prompts:
            with self.subTest(question=q):
                self.assertEqual(answer(q,DATA).get("selected"),[1,4])

    def test_random_reuse(self):
        rng=Random(5561)
        models=[Session(OPS[i][0],DATA,draft=BASE) for i in (5,7,8,10)]
        for _ in range(90):
            batch=[dict(군=rng.choice(["바다","하늘","들판"]),표식="가",관찰=rng.randrange(100),기준=4)
                   for i in range(rng.randrange(1,45))]
            groups={k:[r["관찰"] for r in batch if r["군"]==k] for k in {r["군"] for r in batch}}
            needed=[{k:median(nums) for k,nums in groups.items()},
                    sum(sum(nums)-max(nums) for nums in groups.values()),
                    sum(sum(nums)-min(nums) for nums in groups.values()),
                    sum(r["관찰"]*(3 if r["군"]=="하늘" else 1) for r in batch)]
            self.assertEqual([m.apply(batch).get("value") for m in models],needed)

    def test_corrupt_batch_rule(self):
        s=Session(OPS[7][0],DATA)
        s.guide["plan"]["n"]=6
        self.assertEqual(s.apply()["status"],"HOLD")


if __name__=="__main__":
    unittest.main()

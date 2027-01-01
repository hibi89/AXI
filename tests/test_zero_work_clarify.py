"""Do not lose hidden restrictions or make unsupported decisions while adapting prose."""
from pathlib import Path
from copy import deepcopy
import sys,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero_work import answer,verify
from axi.zero_order import explain_order


DATA="상태,분류,소요(분),운임(원)\n일반,포장,21,120\n그린,배송,30,260\n일반,배송,31,470"
POS=[
    ("혹시 다음 메모에서 분류가 배송인 기록의 운임(원)을 모두 더해 주실 수 있나요?",730),
    ("업무 메모에 따르면, 소요가 30분 초과인 건이 몇 건인지 확인해줄래?",1),
    ("분야 동아리 행사에서 상태가 일반인 행의 운임 합계를 확인해 주시겠어요?",590),
    ("작업 중인 문서입니다. 소요가 30분 미만인 항목의 운임 합계",120),
    ("소요가 가장 낮은 값을 확인해 주시겠어요?",21),
    ("운임(원)의 최댓값을 알려줘.",470),
    ("소요가 최대 30분이고 상태가 일반인 건 몇 개야?",1),
    ("분류가 배송인 건의 가장 긴 소요는 몇 분이야?",31),
    ("기록에 따르면, 상태가 그린이거나 소요가 30분을 넘는 건수",2),
    ("업무 메모에 따르면, 전체 운임의 합계는?",850),
    ("분류가 포장인 경우 운임을 원래 금액의 세 배로 변경하고, 다른 분류는 원래대로 유지한 상태에서 운임 총합을 알려줘.",1090),
]
NEG=[
    "내일 메모에서 운임 합계를 알려줘.",
    "지난달 메모에서 운임을 모두 합산해 주시겠어요?",
    "그린 전용 자료에서 전체 운임 합계를 계산해 주세요.",
    "취소를 포함하지 않은 기록에서 전체 운임 합계를 알려줘.",
    "주말 자료야. 전체 운임 합계를 알려줘.",
    "전체 소요(시간) 합계를 알려 주세요.",
    "분류가 포장이면 운임을 두 배로 적용하고 다른 상태는 그대로 해서 운임 합계",
    "소요가 30분 미만인 항목의 운임 합계를 계산하고 메일 보내 줘.",
    "운임(만원)의 최댓값을 알려줘.",
    "분류가 배송인 건의 가장 긴 소요는 몇 초야?",
    "소요가 30분을 넘거나 상태가 일반이고 분류가 배송인 건수",
    "상태, 소요, 운임 열을 기준으로 전체 운임의 합계를 알려줘.",
    "운임이 과다한 기록의 소요 합계를 확인해줄래?",
    "주문이 지난번보다 줄어든 행의 운임 합계를 확인해줄래?",
    "상태가 그린인 자료야. 전체 운임을 합쳐 줘.",
]
ORDER_NEG=[
    "준비, 정리, 마감 네 단계야. 준비는 처음이야. 마감은 마지막이야. 순서는?",
    "작업은 출발, 환승, 도착. 출발은 처음이야. 도착은 마지막. 역순으로 순서를 알려줘.",
    "작업은 하양, 검정. 하양이 먼저라고 치자. 순서는?",
    "등록 후에 취소하지마. 순서는?",
    "검수, 포장 두 단계야. 검수 없이는 포장 못 해. 만약 늦으면 생략해. 순번은?",
    "절단은 재단 뒤에 와. 작업을 실제로 실행해. 순서를 알려 줘.",
    "A보다 B가 먼저야. 순서가 맞으면 실제로 게시해줘.",
]


class ProseAndQuestions(unittest.TestCase):
    def test_paraphrases(self):
        for q,want in POS:
            with self.subTest(q=q):
                got=answer(q,DATA)
                self.assertEqual(got.get("value"),want,got)
                self.assertTrue(verify(q,DATA,got))

    def test_unresolved_constraints(self):
        for q in NEG+ORDER_NEG:
            with self.subTest(q=q):
                got=answer(q,DATA if q in NEG else None)
                self.assertEqual(got["status"],"HOLD",got)
                self.assertNotIn("value",got)

    def test_discriminating_question(self):
        q="작업은 가공, 청소, 포장. 가공은 포장보다 먼저야. 순서를 알려줘."
        a=answer(q,"")
        self.assertTrue(verify(q,"",a))
        self.assertEqual(sorted(t["remaining"] for t in a["audit"]["ask"]),[1,2])
        self.assertIn("추가 조건 후보",explain_order(a))
        b=deepcopy(a)
        b["audit"]["ask"][0]["remaining"]=0
        self.assertFalse(verify(q,"",b))
        self.assertEqual(a,answer(q,None))
        self.assertEqual(a,answer(q,"  "))


if __name__=="__main__":
    unittest.main()

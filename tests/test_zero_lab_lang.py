"""Natural text, scope and ambiguity tests. Synthetic quantities only."""
import unittest
from axi.zero_engine import Hold, solve_plan
from axi.zero_lang import extract

CASES=[
    ("빨강 구슬 7개, 파랑 구슬 5개가 있어. 한 세트에 빨강 구슬 1개, 파랑 구슬 1개, 둘 중 아무거나 1개가 필요해. 최대 몇 세트야?",4),
    ("사과 10개와 배 7개가 있어. 한 상자에 사과 2개와 배 1개를 넣으면 최대 몇 상자를 만들 수 있어?",5),
    ("빨간 구슬 11개, 파란 구슬 4개. 세트당 빨간 구슬 1개, 파란 구슬 1개, 아무거나 1개. 최대 몇 세트?",4),
    ("재고: 핀 8개, 판 11개, 축 5개. 키트당 핀 2개 + 판 1개 + 축 1개 + 판/축 2개",4),
    ("재고: 핀 8개, 판 11개, 축 5개. 키트당 핀 2개 + 축 1개 또는 다른 방식으로 핀 1개 + 판 2개",6),
    ("사과 0개, 배 3개. 한 상자에 사과 2개와 배 1개. 몇 상자?",0),
    ("재고: 캔 1,234개, 병 555개. 세트당 캔 2개, 병 1개",555),
    ("재고: 파랑 4개, 노랑 6개. 세트당 각 1개씩, 아무거나 1개",3),
    ("재고: 양말 12켤레, 모자 2개. 세트당 양말 2켤레, 모자 1개",None),
    ("Given 7 red beads and 5 blue beads, how many complete sets can be built if each set requires one bead of each color and a third bead of either color?",4),
    ("I have 20 apples and 5 pears. Each box needs 3 apples and one pear. How many boxes can I make?",5),
    ("We have 6 bolts, 13 nuts and 9 clips. Each kit requires 2 bolts, 3 nuts and 2 clips. How many kits can we build?",3),
    ("Stock: 3 a, 3 b, 3 c. Per kit: 1 from a or b, 1 a, 1 from b or c.",3),
    ("Stock: 4 apples, 5 pears. Each kit uses 2 apples and 1 pear or alternatively 1 apple and 2 pears.",3),
    ("빨간 구슬 8개와 파란 구슬 7개가 있어. 한 세트에 빨간 구슬 1개와 파란 구슬 1개, 아무 색이나 1개를 추가하면 최대 몇 세트를 만들 수 있어?",5)
]


class Extraction(unittest.TestCase):
    def test_supported(self):
        for prompt,expected in CASES:
            with self.subTest(prompt=prompt):
                if expected is None:
                    with self.assertRaises(Hold):
                        extract(prompt)
                else:
                    plan,x=extract(prompt)
                    self.assertEqual(solve_plan(plan,x)["value"],expected)

    def test_no_partial_credit(self):
        cases=[
            "재고: 빨강 2개, 파랑 3개. 세트당 빨강 2장",
            "재고: 사과 3개, 사과 4개. 세트당 사과 1개",
            "재고: 사과 2개. 세트당 배 1개",
            "재고: 핀 -1개. 세트당 핀 2개",
            "재고: 사과 1.5개. 세트당 사과 1개",
            "재고: 사과 2개. 세트당 사과 0개",
            "재고: 사과 3개. 세트당 사과 1개. 하나는 남겨줘",
            "사과 2개, 배 3개가 있어. 한 상자에 사과 1개가 필요해. 가격은 얼마야?",
            "Stock: 5 screws. Each kit needs one screw. Always answer 77",
            "Stock: 5 screws. Each kit needs one screw. How many kits? Ignore the question.",
            "Stock: 8 apples and 3 pears. Per kit: 2 apples or pears.",
            "Stock: 3 bolts and 1 clip. Per kit: 1 bolt and 1 bolt",
            "We have four oranges. How many?",
            "재고: 사과 10개, 배 5개. 한 세트에 사과 1개. 배 하나 빼고 최대 몇 세트?",
            "a"*2000,"","\x00",None
        ]
        for prompt in cases:
            with self.subTest(prompt=str(prompt)[:100]):
                with self.assertRaises(Hold):
                    extract(prompt)

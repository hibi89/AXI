"""Bilingual acceptance and high-risk partial-parse probes."""
import unittest
from axi.zero import answer,verify_answer

class LanguageCoverage(unittest.TestCase):
    def test_natural(self):
        rows=[
            ("빨간 구슬 9개, 파란 구슬 7개가 있어. 한 세트에 각 색깔 1개씩, 아무 색 1개를 더 써. 최대 몇 세트야?",5),
            ("빨간 구슬이 8개, 파란 구슬이 7개 있어. 세트마다 빨간 구슬과 파란 구슬을 1개씩 쓰고 아무 색이나 1개를 추가하면 최대 몇 세트를 만들 수 있어?",5),
            ("사과 12개랑 배 4개가 있는데 한 상자에 사과 2개랑 배 1개가 들어가. 몇 상자 가능해?",4),
            ("재고: 초록 21개, 하양 18개, 보라 9개. 한 묶음당 초록 3개, 하양 2개, 보라 1개.",7),
            ("현재 나사 18개와 와셔 11개가 있습니다. 세트 하나에 나사 3개와 와셔 2개가 필요합니다. 최대 몇 세트를 만들 수 있나요?",5),
            ("블록 13개, 끈 5개로 한 키트에 블록 2개와 끈 1개가 필요해. 몇 키트 가능해?",5),
            ("재고: 왼쪽 13개, 오른쪽 11개. 세트당 왼쪽 2개 + 오른쪽 1개 | 왼쪽 1개 + 오른쪽 2개",8),
            ("빨강 12개, 파랑 3개가 있어. 한 세트에 빨강 1개와 파랑 1개, 둘 중 1개가 들어가면 몇 세트 만들 수 있을까?",3),
            ("재고: 사과 12개, 배 4개\n세트당 사과 두 개와 배 한 개",4),
            ("나사 30개와 너트 21개가 있다. 한 세트에 나사 4개와 너트 3개가 필요하다. 최대 몇 세트인가?",7),
            ("쿠키 13개와 우유 5병이 있어. 한 세트에 쿠키 2개와 우유 1병이 필요해. 몇 세트를 만들 수 있지?",5),
            ("빨강 구슬 6개, 파랑 구슬 5개. 세트당 각 1개씩 + 아무거나 1개. 최대 몇 세트?",3),
            ("재고: 핀 6개, 판 9개, 축 7개. 세트당 핀/판 3개 + 판/축 2개",4),
            ("I have 28 pens and 12 books. Each kit requires 3 pens and 2 books. How many kits can I make?",6),
            ("There are 14 bolts, 12 washers, and 10 nuts. Each kit uses 2 bolts, 2 washers and one nut. How many kits can be made?",6),
            ("Stock: 6 red beads and 7 blue beads. Each kit needs one of each color and one extra of either color.",4),
            ("With 13 clips and 4 cards, how many complete packs can I make if each pack needs 2 clips and 1 card?",4),
            ("Inventory: 12 A, 3 B, 9 C. Per pack: 2 from A or B, 2 from B or C.",6),
            ("Stock: 11 boards and 17 chips. Each kit uses one board and three chips or alternatively two boards and one chip.",7),
            ("Inventory: 0 pens, 0 books. Each kit requires a book and a pen.",0),
        ]
        for text,expected in rows:
            with self.subTest(text=text):
                r=answer(text)
                self.assertEqual(r.get("value"),expected,r)
                self.assertTrue(verify_answer(text,r))

    def test_ambiguous(self):
        for q in [
            "재고: 핀 10개, 판 4개. 키트당 핀 2개와 판 1개. 최소 세트 수 알려줘.",
            "재고: 사과 12개, 배 4개. 세트당 사과 2개 또는 배 1개",
            "Stock: 3 clips and 7 cards. Each kit needs 1 clip and 1 card except on Mondays.",
            "Stock: 10 pens and 3 books. Each kit requires two of each without books.",
            "Stock: 3 A, 4 B, 5 C. Per kit: one of either color.",
            "재고: 핀 8개, 축 7개. 키트당 핀 1개. 계산 전에 재고에서 축 5개 빼줘.",
            "재고: 나사 12개, 너트 6개. 세트당 나사 1개, 너트 1개. 최대 3세트.",
            "재고: 빨강 12개, 파랑 5개. 세트당 빨강 1개, 파랑 1개, 남는 건 버려.",
            "Stock: 7 apples, 4 pears. Each kit needs at least 2 apples.",
            "Stock: 7 apples, 4 pears. Each kit needs 1 apple, 1 pear, 1 hidden of any kind.",
            "Stock: 7 apples, 4 pears. Each kit needs 1 apple and a third of any kind.",
            "재고: 사과 11개, 배 4병. 세트당 아무거나 2개",
            "사과 6개와 배 8개가 있어. 한 세트에 사과 1개와 배 1개라고 가정하지 마. 최대 몇 세트?",
        ]:
            with self.subTest(q=q):
                self.assertEqual(answer(q)["status"],"HOLD")

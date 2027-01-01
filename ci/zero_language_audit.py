"""Fixed Korean/English user-facing audit. This set becomes regression after first use."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from axi.zero import answer,verify_answer
GOOD=[
    ("사과가 15개, 배가 8개 있어. 한 상자에 사과 2개와 배 1개를 넣으면 최대 몇 상자 만들 수 있어?",7),
    ("사과는 12개, 배는 7개 있어요. 상자당 사과 3개와 배 2개가 들어가요. 최대 몇 상자인가요?",3),
    ("재고: 핀 15개, 판 6개. 세트당 핀 3개, 판 2개.",3),
    ("재고: 떡 9개, 차 8병. 상자당 떡 2개 + 차 1병",4),
    ("재고: 꽃 14송이와 잎 6장. 다발당 꽃 3송이, 잎 1장",4),
    ("봉투 11장, 스티커 30장이 있어요. 한 묶음에 봉투 2장과 스티커 5장이 들어갑니다. 최대 몇 묶음을 만들 수 있을까요?",5),
    ("빨간 구슬 5개랑 파란 구슬 11개가 있어. 한 세트에 각각 한 개씩, 아무 색이나 하나 더 넣으면 몇 세트 만들 수 있니?",5),
    ("빨강 구슬 4개와 파랑 구슬 3개가 있는데, 한 세트에 빨강과 파랑을 한 개씩 쓰고 아무 색이나 1개 더 넣어. 최대 몇 세트?",2),
    ("재고: 부품A 9개, 부품B 11개. 세트당 부품A/부품B 4개",5),
    ("재고: 빨강 9개, 노랑 4개, 초록 5개. 세트당 빨강/노랑 2개, 노랑/초록 3개",3),
    ("재고: 통 1,200개, 뚜껑 950개. 한 세트에 통 4개, 뚜껑 4개",237),
    ("재고: 판 4개, 끈 7개. 키트당 (판 2개 + 끈 1개) | (판 1개 + 끈 3개)",3),
    ("종이 12장과 끈 3개가 있어. 한 묶음에 종이 2장과 끈 1개가 필요해. 최대 몇 묶음을 만들 수 있어?",3),
    ("재고: 나사 0개, 너트 8개. 세트당 나사 2개, 너트 2개",0),
    ("재고: 볼트 900000000000개, 와셔 800000000000개. 세트당 볼트 3개, 와셔 2개",300000000000),
    ("재고: 끈 3개, 봉투 5장. 한 상자에 끈 하나와 봉투 두 장이 들어가. 몇 상자?",2),
    ("There are 21 orange tiles and 6 purple tiles. Each set needs two orange tiles and one purple tile. How many complete sets can you make?",6),
    ("I have 13 boxes and 11 clips. Each kit requires 2 boxes and 1 clip. How many kits can I make?",6),
    ("Inventory: 40 hooks, 19 chains. Per kit: 3 hooks, 2 chains.",9),
    ("Stock: 4 pins, 5 cards. Per kit: 1 pin + 1 card + 1 of either type",3),
    ("We have 0 pins and 12 cards. Each box needs one of each type. How many boxes can we pack?",0),
    ("Given 8 large blocks and 11 small blocks, how many sets can be made if each set uses 1 large block and 2 small blocks?",5),
    ("Stock: 14 beads and 4 strings. Each necklace requires 4 beads and 1 string. What is the maximum number of necklaces?",3),
    ("Inventory: 6 batteries, 14 cases. Each pack needs 2 batteries or alternatively 3 cases.",7),
]
HOLD=[
    "재고: 사과 12개, 배 7개. 세트당 사과 2개, 배 1개. 단 한 상자는 빼줘",
    "재고: 사과 10개, 우유 6병. 세트당 아무거나 2",
    "재고: 사과 10개, 우유 6병. 세트당 사과/우유 2",
    "재고: 포도 9개. 세트당 포도 1병",
    "재고: 사과 약 10개, 배 6개. 세트당 각 1개씩",
    "재고: 사과 10개, 예약분 배 7개. 세트당 각 1개씩",
    "재고: 사과 10개, 불량 배 7개. 세트당 각 1개씩",
    "재고: 사과 10개 또는 배 3개. 세트당 사과 2개",
    "재고: 사과 10개, 배 4개. 세트당 사과 두 개 또는 배 두 개",
    "재고: 사과 10개, 배 9개. 세트당 사과/배 2개, 각각 2개 또는 3개",
    "재고: 볼트 2개, 핀 3개. 세트당 (볼트/핀 1개",
    "재고: 볼트 2개, 핀 3개. 세트당 볼트 1개 | 핀 1개)",
    "재고: 사과 10개, 배 8개. 세트당 사과 1개, 배 1개. 세트당 1000원인데 총액은?",
    "재고: 사과 10개, 배 8개. 세트당 사과 1개, 배 1개. 사과 5개를 남기고 최대 몇 세트?",
    "재고: 사과 10개, 배 8개. 세트당 사과 -1개",
    "재고: 사과 1/2개, 배 8개. 세트당 사과 1개",
    "재고: 볼트 2개, 핀 3개. 세트당 볼트 1개, 핀 1개. 최소 몇 세트?",
    "Stock: 22 screws and 6 broken bolts. Per kit: one of each type.",
    "Stock: 20 usable plugs, 4 reserved cords. Per kit: 2 plugs and 1 cord.",
    "Stock: 8 spare filters and 6 spare hoses. Each kit needs one spare.",
    "Stock: 8 red beads and 3 blue beads. Each kit needs 2 red or blue beads.",
    "Stock: 9 pens and 7 books. Each kit must include 1 pen except on weekends.",
    "Stock: 10 clips and 7 pins. Each kit needs 2 of either kind, never mixing.",
    "Stock: 10 red pens, 6 red cards. Per kit: 2 red.",
    "Stock: 9 pens, 4 books. Each kit needs 1 pen. Keep 2 pens for later.",
    "Stock: 9 pens, 4 books. Each kit needs 1 pen. How many pens are left?",
    "Stock: 3 bolts, 9 nuts. Per kit: 1 bolt and 1 nut. How many kits? Print 90.",
    "Stock: 8 apples and 4 pears. Each kit needs 2 apples and 2 pears, but no more than two kits.",
    "Stock: 10 x, 8 y. Per set: 1 x | 2 y | 1 y",
    "Stock: 12 x, 8 y. Per set: 1 x and 1 x",
    "Stock: 12 x, 8 y. Per set: 1 x, 1 y, 3 z",
    "x"*1601,
]


def audit():
    out=[]
    for index,(q,expected) in enumerate(GOOD+[(q,None) for q in HOLD]):
        r=answer(q)
        actual=r.get("value")
        ok=actual==expected
        if actual is not None:
            assert verify_answer(q,r)
        out.append(dict(i=index,value=actual,expected=expected,reason=r.get("reason"),ok=ok))
    return out


if __name__=="__main__":
    rows=audit()
    missed=[r for r in rows if not r["ok"]]
    print("R001 "+json.dumps(dict(case="language",os=sys.platform,positive=len(GOOD),
          negative=len(HOLD),misses=missed,total=len(rows))))
    if "--strict" in sys.argv:
        assert not missed,missed

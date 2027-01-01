"""Public synthetic task texts only. No expected consumption vectors here."""
from random import Random
TEMPLATES={
 "shelter":"We have {0} poles and {1} pegs. Each kit uses 3 poles and 7 pegs. How many kits can we assemble?",
 "mosaic":"Inventory: {0} amber tiles, {1} violet tiles. Each set requires 1 amber, 2 violet and 3 extra of either color. How many sets are possible?",
 "samples":"Stock: {0} iron, {1} zinc and {2} copper. Each pack requires 3 from iron or zinc, 2 from zinc or copper and 1 copper. How many packs can be made?",
 "drives":"Stock: {0} disks and {1} cables. Each unit uses 3 disks and 1 cable or alternatively 1 disk and 4 cables. How many units can we build?",
 "필름":"재고: 빨강 {0}장, 파랑 {1}장, 노랑 {2}장. 세트당 빨강 1장, 노랑 2장, 아무거나 2장. 최대 몇 세트?",
 "잔치":"재고: 떡 {0}개, 과일 {1}개, 약과 {2}개. 한 상자에 떡 3개와 약과 1개 또는 다른 방식으로 떡 1개와 과일 4개를 넣으면 최대 몇 상자를 만들 수 있어?",
 "인쇄":"재고: 표지 {0}장, 내지 {1}장, 쿠폰 {2}장. 묶음당 표지 2장, 내지 5장, 쿠폰 3장, 내지/쿠폰 1장. 최대 몇 묶음?",
 "배지":"재고: 고리 {0}개, 판 {1}개, 끈 {2}개, 자석 {3}개. 키트당 고리 1개 + 판/자석 3개 + 끈 2개 + 고리/끈 2개. 최대 몇 키트?",
}

def rows(name):
    n=TEMPLATES[name].count("{")
    rng=Random("axi-independent-32-"+name)
    values=[]
    while len(values)<65:
        row=tuple(rng.randrange(13,33) for _ in range(n))
        if row not in values:
            values.append(row)
    return values

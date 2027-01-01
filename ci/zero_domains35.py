"""Bilingual task texts and quantities without reference outputs."""
from random import Random
TEMPLATES={
 "boxes":"Put {0} parts into boxes holding {1} each. How many boxes do we need?",
 "empty":"물건 {0}개를 한 상자에 {1}개씩 넣으면 마지막 상자에 남는 자리는 몇 칸이야?",
 "extra":"Pack {0} apples in boxes of {1}. We already have {2} boxes. How many extra boxes are needed?",
 "posts":"길이 {0}m인 직선 길 양 끝에 기둥을 세우고 간격은 최대 {1}m입니다. 최소 몇 개가 필요한가요?",
 "cycles":"Start with {0} units. Each cycle spends {1} and then restores {2}. How many complete cycles are possible?",
 "both":"두 알람이 각각 {0}초와 {1}초마다 울려요. 0초를 빼고 {2}초까지 동시에 울리는 횟수는?",
 "either":"Two bells ring every {0} and {1} seconds respectively. Excluding zero through second {2}, count seconds when at least one bell rings.",
 "exclusive":"두 신호가 {0}초와 {1}초마다 울릴 때, 0초를 제외하고 {2}초까지 하나만 울리는 횟수는?",
}


def rows(name):
    rng=Random("axi-number-35-"+name)
    out=[]
    for _ in range(5000):
        if name in ("both","either","exclusive"):
            row=(rng.randint(1,18),rng.randint(1,18),rng.randint(32,320))
        elif name=="cycles":
            b=rng.randint(1,32)
            row=(rng.randint(16,220),b,rng.randrange(b))
        elif name=="extra":
            row=(rng.randint(25,160),rng.randint(1,24),rng.randint(0,15))
        else:
            row=(rng.randint(25,260),rng.randint(1,28))
        if row not in out:
            out.append(row)
        if len(out)==65:
            return out
    raise RuntimeError("seed")

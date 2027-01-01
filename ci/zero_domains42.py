"""R042 frozen inputs. Source has no answers, grading functions or model hints."""
from random import Random

KITS={
    "routing":"재고: 서쪽 {0}개, 남쪽 {1}개, 동쪽 {2}개, 북쪽 {3}개. 세트당 서쪽/남쪽 1개 + 남쪽/동쪽 2개 + 동쪽/북쪽 1개 + 북쪽/서쪽 2개",
    "restoration":"재고: 바탕 {0}장, 면지 {1}장, 속지 {2}장, 겉지 {3}장. 묶음당 바탕 2장 + 면지 2장 + 겉지 1장 | 바탕 1장 + 속지 3장 + 겉지 2장",
    "ceramic":"재고: 청색 {0}개, 백색 {1}개, 흑색 {2}개. 세트당 청색/백색 2개 + 청색/흑색 2개 + 백색/흑색 2개",
    "delegation":"재고: 통역 {0}명, 안내 {1}명, 기획 {2}명, 촬영 {3}명. 팀당 통역 2명 + 안내/기획/촬영 3명 + 안내/촬영 2명 + 기획 1명",
    "sailing":"Stock: {0} sails, {1} ropes, {2} rings, {3} floats. Per kit: 2 sails, 1 rope and 2 rings or alternatively 1 sail, 4 ropes and 1 float.",
    "fabrication":"Inventory: {0} plates, {1} brackets, {2} blocks and {3} mounts. Per kit: 2 from plates or brackets, 2 from plates or blocks, 1 from plates or mounts and 2 plates.",
    "lighting":"Stock: {0} bulbs, {1} cables and {2} sockets. Each set uses 6 bulbs and 1 cable or alternatively 1 bulb, 1 cable and 3 sockets. How many sets can we make?",
    "garden":"Stock: {0} seeds, {1} bulbs, {2} pots and {3} trays. Per kit: 1 from seeds or bulbs, 3 from pots or trays, 1 from bulbs or trays and 2 pots.",
}

OTHER={
    "shuttle":"셔틀은 0분부터 {1}분 간격으로 출발한다. {0}분에 도착했고 그때 출발하는 차도 탈 수 있다. 대기 시간은 몇 분인가?",
    "gallery":"사진 {0}장을 한 화면에 최대 {1}장씩 표시한다. 두 번째 화면부터는 직전 마지막 한 장을 맨 앞에 또 표시한다. 최소 몇 화면이 필요한가?",
    "cascade":"첫날 한 명이 소식지를 받는다. 수신자는 정확히 다음 날 새 사람 {1}명에게 한 번씩 전달하고 그 뒤로 보내지 않는다. {0}일째까지 받은 사람은 총 몇 명인가?",
    "duty":"첫날 근무부터 시작해 {1}일 근무하고 {2}일 쉰다. 이 주기를 반복하면 처음 {0}일 중 근무일은 며칠인가?",
    "cursor":"On a circular display labelled 0 through {1} exclusive, start at marker {2}. Advance {0} places clockwise toward increasing labels. Which label is reached?",
    "playoff":"A single-elimination tournament starts with {0} players. In each round all remaining players are paired and winners advance. An unpaired player advances automatically. How many rounds until one remains?",
    "reservoir":"A tank holds {0} units at the start. Each day remove up to {1} units, then add {2} units. There is no upper limit. How many units remain after {3} days?",
    "stair":"A staircase has {0} steps. Starting at ground level, each move climbs either one step or exactly {1} steps. How many distinct ordered sequences reach the top exactly?",
}
ALL={**KITS,**OTHER}
DIRECT=(0,16,32,48)


def rows(name):
    rng=Random("frozen-zero-transfer-42/"+name)
    out=[]
    while len(out)<65:
        def sample(low,high):
            return rng.randint(low,high)
        if name in KITS:
            n=KITS[name].count("{")
            x=tuple(sample(14,52) for _ in range(n))
        elif name=="shuttle":
            x=(sample(1,300),sample(4,25))
        elif name=="gallery":
            x=(sample(12,300),sample(3,15))
        elif name=="cascade":
            x=(sample(2,11),sample(2,9))
        elif name=="duty":
            x=(sample(14,104),sample(2,7),sample(1,5))
        elif name=="cursor":
            size=sample(4,50)
            x=(sample(1,200),size,sample(0,size-1))
        elif name=="playoff":
            x=(sample(2,300),)
        elif name=="reservoir":
            x=(sample(1,70),sample(2,13),sample(1,9),sample(2,18))
        else:
            x=(sample(4,40),sample(2,5))
        if x not in out:
            out.append(x)
    assert len(set(out))==65
    return out

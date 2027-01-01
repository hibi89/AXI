"""Frozen new resource contracts. Only inputs are available at selection."""
import random
from axi.task import digest

TEXT={
 "axles": "You have {shafts} rods, {cogs} wheels and {stops} pins. Each kit uses 2 rods, 4 wheels and 3 pins. How many kits can you build?",
 "crates": "We have {red} red tiles and {blue} blue tiles. Each box requires two red tiles, one blue tile and two extra of either color. How many boxes can we make?",
 "glue": "Stock: {silver} silver clips, {gold} gold clips and {steel} steel clips. Each pack needs 2 from silver or gold and 3 from gold or steel. How many packs can be made?",
 "lights": "Given {lamps} bulbs and {wire} cords, how many complete sets can be built if each set requires 2 bulbs and 5 cords or alternatively 5 bulbs and 1 cord?",
 "bouquet": "재고: 장미 {r}송이, 백합 {b}송이, 안개꽃 {s}송이. 다발당 장미 2송이, 백합 1송이, 안개꽃 2송이, 장미/백합 1송이. 최대 몇 다발?",
 "lunch": "재고: 김밥 {rice}개, 사과 {fruit}개, 주스 {drink}개. 한 상자에 김밥 1개와 사과 2개 또는 다른 방식으로 김밥 2개와 주스 3개를 넣으면 최대 몇 상자를 만들 수 있어?",
 "paper": "재고: 청색 {az}장, 황색 {yl}장, 녹색 {gn}장. 묶음당 각 2장씩, 아무거나 3장. 최대 몇 묶음?",
 "tools": "재고: 드릴 {d}개, 톱 {s}개, 망치 {h}개, 렌치 {w}개. 세트당 드릴 1개, 드릴/톱 2개, 톱/망치 1개, 망치/렌치 2개. 최대 몇 세트?",
}
import re
TASKS={}
for name,line in TEXT.items():
    fields=re.findall(r"{([a-z]+)}",line)
    TASKS[name]=(line.format(**dict(zip(fields,fields))),"count",dict.fromkeys(fields,(0,24)))

def inputs(name,seed,count,edges=False,exclude=()):
    rng=random.Random(seed+name)
    domain=TASKS[name][2]
    seen=set(exclude)
    batch=[]
    for attempt in range(10000):
        x={}
        for key,d in domain.items():
            if type(d[0]) is int:
                lo,hi=d
                x[key]=rng.choice([lo,hi,lo+1,hi-1]) if edges and attempt<12 else rng.randint(lo,hi)
            else:
                k=attempt%6 if edges and attempt<12 else rng.randrange(0,15)
                items=[rng.choice(d[1:]) if d[0]=="words" else rng.randint(*d[1:]) for _ in range(k)]
                if k and attempt%4==1:
                    items=[items[0]]*k
                x[key]=items
        code=digest(x)
        if code not in seen:
            seen.add(code)
            batch.append(x)
        if len(batch)==count:
            return batch
    raise ValueError("insufficient unique inputs")

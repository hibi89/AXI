"""Same-contract prompt audit plus eight additional synthetic resource contracts."""
from random import Random
from zero_domains32 import TEMPLATES as OLD,rows as originals
NEW={
 "audio":"We have {0} loops and {1} hits. Each pack requires 5 loops and 2 hits. How many packs can we create?",
 "survey":"Stock: {0} maps and {1} flags. Each team needs 2 maps, 1 flag and 1 extra of either type. How many teams can be formed?",
 "fixture":"Inventory: {0} clips, {1} hooks and {2} bolts. Per kit: 2 from clips or hooks, 2 from hooks or bolts and 1 hook.",
 "studio":"Stock: {0} lamps, {1} stands and {2} panels. Each set requires 2 lamps and 3 stands or alternatively 3 lamps and 2 panels. How many sets can we build?",
 "학습":"재고: 공책 {0}권, 연필 {1}자루, 지우개 {2}개. 세트당 공책 3권, 연필 2자루, 지우개 1개",
 "모둠":"재고: 진행자 {0}명, 발표자 {1}명, 기록자 {2}명. 팀당 각 1명씩, 아무거나 2명. 최대 몇 팀?",
 "영상":"재고: 영상 {0}개, 사진 {1}개. 묶음당 영상 2개 + 사진 3개 | 영상 4개 + 사진 1개",
 "직물":"재고: 면 {0}장, 마 {1}장, 모 {2}장, 견 {3}장. 세트당 면/마 2장 + 마/모 3장 + 모/견 1장 + 견 2장",
}
TEMPLATES={**OLD,**NEW}


def rows(name):
    if name in OLD:
        return originals(name)
    n=NEW[name].count("{")
    rng=Random("case34-"+name)
    out=[]
    while len(out)<65:
        v=tuple(rng.randint(13,33) for _ in range(n))
        if v not in out:
            out.append(v)
    return out

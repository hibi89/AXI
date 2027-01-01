"""Independent hand-written specifications. No product classifier, solver or example IDs."""
from statistics import median
from reference_r059 import draft_matches,draft_value


def select(name,r):
    if name=="glaze":return r["유약"]=="투명" and r["폭"]>18
    if name=="locker":return r["보관"]>=5 or r["등급"]=="임시"
    if name=="surf":return r["체공"]>=7 and r["판정"]!="기권"
    if name=="engrave":return r["종류"] in {"목판","동판"} and r["상태"]!="파손"
    if name=="tide":return r["관측"]>r["예정"]
    if name=="family":return r["참가"]=="확정"
    if name=="aquarium":return 23<=r["수온"]<27 and r["점검"]=="완료"
    if name=="baking":return r["경력"]<=8 or r["구분"]=="장려"
    if name=="solar":return r["발전량"]<r["목표"]
    if name=="rivers":return r["구분"]=="지류"
    if name=="float":return r["동력"]=="전기"
    if name=="auction":return r["응찰"]<=3 and r["결과"]=="낙찰"
    if name=="ferry":return r["승선"]=="확정" and r["갑판"]=="상층" and r["티켓"]!="초대권"
    if name=="stills":return r["구분"]=="실내"
    if name=="chimes":return 4<r["울림"]<=11
    if name=="yards":return r["품질"]!="미달"
    if name=="dry":return r["전"]-r["후"]>12
    if name=="cafe":return r["결제"]=="완료"
    if name=="stamps":return r["발행"]<1987 and r["보존"]=="양호"
    if name=="shuttle":return r["노선"]=="동문" or r["횟수"]>=4
    if name=="webinar":return 32<=r["청취"]<67
    if name=="color":return r["색상"] in {"빨강","보라"} and r["용도"]!="시제품"
    if name=="satchel":return r["견적"]>r["예산"]
    if name=="forge":return r["재료"]=="은"
    if name=="trails":return r["공개"]=="승인"
    if name=="rehearsal":return r["리허설"]=="완료" and r["담당"]=="해설"
    if name=="census":return r["관찰"]>17 or r["등급"]=="전문가"
    if name=="tokens":return r["판매"]!="증정"
    if name=="arrows":return r["성적"]>=85 and r["자격"]!="실격"
    if name=="bamboo":return r["직경"]<=12
    if name=="display":return r["층"]==3 and r["상태"]=="비어있음"
    if name=="lost":return r["주인"]=="확인" and r["분류"]=="서류"
    if name=="balloons":return r["기체"]=="헬륨"
    if name in {"flame","bikeshed","costume","cork","mushroom","glacier","ropes","orchard",
                "buns","tours","tickets","kiln"}:return True
    raise ValueError(name)


SUM={"locker":"보관료","engrave":"수량","float":"중량","stills":"소모량","carve":"시간",
     "shuttle":"운임","color":"길이","forge":"무게","tokens":"금액","bamboo":"수량","lost":"가액","thimble":"점수"}
GROUP={"bikeshed":("보관소","점유",median),"yards":("농장","수확량",sum),
       "ropes":("팀","횟수",sum),"tours":("언어","소요",min),"tickets":("종류","수량",median),
       "balloons":("구역","용량",sum),"kiln":("재료","소요",max)}
EXTREME={"flame":("밝기",max),"rivers":("너비",min),"mushroom":("높이",max),
         "glacier":("깊이",min),"orchard":("작업시간",median)}


def expect(name,batch):
    if name=="seed":
        ids=sorted(range(1,len(batch)+1),key=lambda i:-batch[i-1]["면적"])[:3]
    elif name in ("carve","thimble"):
        group,key=("작업실","시간") if name=="carve" else ("반","점수")
        skip={}
        for i,row in sorted(enumerate(batch,1),key=lambda pair:-pair[1][key]):
            skip.setdefault(row[group],i)
        ids=[i for i in range(1,len(batch)+1) if i not in skip.values()]
    else:
        ids=[i for i,row in enumerate(batch,1) if select(name,row)]
    chosen=[batch[i-1] for i in ids]
    if name in SUM:
        value=sum(row[SUM[name]] for row in chosen)
    elif name in GROUP:
        group,key,agg=GROUP[name]
        value={label:agg([r[key] for r in chosen if r[group]==label]) for label in {r[group] for r in chosen}}
    elif name in EXTREME:
        key,agg=EXTREME[name]
        if not chosen:raise ValueError(name)
        value=agg([r[key] for r in chosen])
    elif name in ("surf","baking","ferry","seed","webinar","census","arrows"):
        value=[r["이름"] for r in chosen]
    elif name in ("family","trails"):
        key="가족명" if name=="family" else "코스"
        value=len({r[key] for r in chosen})
    elif name=="costume":
        value=sum(r["세탁비"]*(2 if r["역할"]=="주연" else 1) for r in chosen)
    elif name=="buns":
        value=sum(r["점수"]*(3 if r["방식"]=="수제" else 1) for r in chosen)
    elif name=="cork":
        value=sum((sum(r["수량"] for r in chosen if r["색"]==col)+7)//8 for col in {r["색"] for r in chosen})
    elif name=="dry":
        value=sum(r["전"]-r["후"] for r in chosen)
    elif name=="cafe":
        value=sum(r["잔수"]*r["가격"]+r["포장비"] for r in chosen)
    elif name in {"glaze","tide","aquarium","solar","auction","chimes","stamps","satchel","rehearsal","display"}:
        value=len(ids)
    else:
        raise ValueError(name)
    return dict(value=value,selected=ids)


def witness(name,result):
    audit=result["policy"].get("audit",{})
    x=audit.get("counterexample")
    if not x or result["policy"].get("reading"):
        return None
    rule=result["proposal"]
    assert audit["decision"]=="refuted" and rule==audit["proposal"]
    if x["kind"]=="selection":
        base=draft_matches(rule,x["row"])
        answer=select(name,x["row"]) if name not in ("carve","thimble","seed") else None
    else:
        assert x["kind"]=="aggregation"
        base=draft_value(rule,x["rows"])
        try:
            answer=expect(name,x["rows"])["value"]
        except ValueError:
            answer=None
    assert base==x["predicted"] and base!=x["required"],x
    return dict(valid=answer is not None and x["required"]==answer,kind=x["kind"],reference=answer)

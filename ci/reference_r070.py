"""R070 independent batch specification. Only imported by the post-run scorer."""
from statistics import median
from reference_r059 import draft_matches,draft_value


def select(name,r):
    if name=="lens":return r["초점"]=="자동" and r["배율"]>=6
    if name=="detour":return r["노면"]=="흙" or r["거리"]<2
    if name=="paper":return r["재질"] in {"한지","천"} and r["처리"]!="반품"
    if name=="puzzle":return r["정답"]>=14 or r["경과"]<=5
    if name=="cabins":return r["체크인"]=="완료"
    if name=="compass":return r["방향"]=="남쪽"
    if name=="climbing":return r["도달"]>=r["목표"]
    if name=="flute":return 15<r["호흡"]<25
    if name=="fabric":return r["무늬"]=="줄무늬"
    if name=="portrait":return r["득표"]>=9 and r["분류"]=="신작"
    if name=="dishes":return r["종류"]=="접시" and r["지름"]>=12 and r["깊이"]>4
    if name=="conference":return r["통역"]=="확정" and r["사용어"]=="불어" and r["근무"]!="원격"
    if name=="jam":return r["내용물"]<r["표시량"]
    if name=="dock":return not 8<=r["톤수"]<16
    if name=="thread":return r["검사"]!="탈락"
    if name in {"limestone","tiles","archive","parking","sprout","weights"}:return True
    raise ValueError(name)


def expect(name,batch):
    ids=list(range(1,len(batch)+1))
    if name=="bread":
        skip={}
        for i in sorted(ids,key=lambda k:batch[k-1]["중량"]):
            skip.setdefault(batch[i-1]["제빵소"],i)
        ids=[k for k in ids if k not in skip.values()]
    elif name=="whistle":
        best=[]
        run=[]
        for i in ids:
            if batch[i-1]["음량"]>=50:run.append(i)
            else:run=[]
            if len(run)>len(best):best=run[:]
        ids=best
    elif name=="cast":
        ids=sorted(ids,key=lambda i:-batch[i-1]["방문"])[1:2]
    else:
        ids=[i for i in ids if select(name,batch[i-1])]
    use=[batch[i-1] for i in ids]
    key={"detour":"소요","paper":"수량","fabric":"길이","bread":"중량"}.get(name)
    if key:value=sum(r[key] for r in use)
    elif name in ("archive","thread"):
        g,k,op=("등급","보관",median) if name=="archive" else ("재료","길이",sum)
        value={v:op([r[k] for r in use if r[g]==v]) for v in {r[g] for r in use}}
    elif name in ("compass","limestone","tiles"):
        k,fn={"compass":("오차",max),"limestone":("두께",median),"tiles":("단가",min)}[name]
        if not use:raise ValueError(name)
        value=fn([r[k] for r in use])
    elif name in ("puzzle","portrait","conference","cast"):value=[r["이름"] for r in use]
    elif name=="cabins":value=len({r["객실"] for r in use})
    elif name=="parking":value=sum(r["요금"]*(3 if r["차종"]=="대형" else 1) for r in use)
    elif name=="sprout":value=sum(r["발아"]-r["이식"] for r in use)
    elif name=="weights":value=sum(300+70*max(0,r["무게"]-5) for r in use)
    elif name in {"lens","climbing","flute","dishes","jam","dock","whistle"}:value=len(ids)
    else:raise ValueError(name)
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
        answer=select(name,x["row"]) if name not in ("bread","whistle","cast") else None
    else:
        assert x["kind"]=="aggregation"
        base=draft_value(rule,x["rows"])
        try:
            answer=expect(name,x["rows"])["value"]
        except ValueError:
            answer=None
    assert base==x["predicted"] and base!=x["required"],x
    return dict(valid=answer is not None and x["required"]==answer,kind=x["kind"],reference=answer)

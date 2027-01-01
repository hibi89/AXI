"""Reference functions from the task descriptions. Import no production interpreter."""
from statistics import median
from reference_r059 import draft_matches,draft_value


def select(name,r):
    if name=="clay":return r["굽기"]=="완료" and r["두께"]<=4
    if name=="deck":return r["좌석"]>80 or r["지붕"]=="개방"
    if name=="relight":return r["점등"]>=12 and r["배치"]!="예비"
    if name=="wool":return r["무게"]>510 and r["색"]=="흰색"
    if name=="relaytime":return r["기록"]<40 and r["결과"]!="실격"
    if name=="tents":return r["풍속"]>=9 and r["설치"]=="정상"
    if name=="film":return (r["구분"]=="단편" or r["장소"]=="소극장") and r["상태"]!="취소"
    if name=="cook":return r["실제"]>r["설정"]
    if name=="jackets":return r["수선"]=="완료"
    if name=="bike":return r["승차권"]!="일반권" and 2<=r["주행"]<8
    if name=="parcel":return r["분류"]=="소포"
    if name=="stage":return r["경력"]>=6 or r["심사"]=="면제"
    if name=="rental":return r["좌석"]=="지정" and r["시간"]>=3 and r["표시"]!="취소"
    if name=="circuit":return r["상태"]=="고장"
    if name=="vouchers":return r["상태"]=="신규" and r["신청액"]<=r["상한"]
    if name=="cycles":return r["상태"]!="폐기"
    if name=="strain":return r["실제"]>r["한도"]
    if name=="boxes":return r["상태"]=="확정"
    if name=="kite":return r["높이"]>63 and r["줄"]!="끊김"
    if name=="seats":return r["예약"]=="정상" and r["사용"]<45
    if name=="crew":return r["승선"]>=6 or r["직책"]=="조장"
    if name=="archives":return r["유형"] in ("도판","서신") and r["소장"]!="대출중"
    if name=="socks":return r["잔여"]<r["기준"]
    if name=="cables":return r["용도"]=="음향"
    if name=="buoys":return r["상태"]=="교체"
    if name=="shelter":return r["반납"]=="당일" and r["점검"]=="완료"
    if name=="rinks":return 19<=r["회전"]<=25
    if name=="hanger":return r["재질"]!="나무"
    if name in {"valves","gauges","rewards","fuel","pots","hops","tunes","badges","passes","cabins"}:return True
    raise ValueError(name)


SUM={"deck":"관리비","relight":"전력","film":"대관료","parcel":"비용","seats":"이용료",
     "archives":"쪽수","cables":"길이","hanger":"수량","brochures":"폐기량"}
GROUP={"gauges":("부두","대기",median),"cycles":("유형","비용",sum),
       "tunes":("파트","연습",sum),"cabins":("구역","체류",max)}
EXTREME={"valves":("압력",min),"circuit":("지연",max),"pots":("무게",max),
         "hops":("수분",min),"badges":("소요",median)}


def expect(name,batch):
    if name=="quiet":
        ids=sorted(range(1,len(batch)+1),key=lambda i:batch[i-1]["소음"])[:2]
    elif name=="brochures":
        skip={}
        for i,row in sorted(enumerate(batch,1),key=lambda pair:pair[1]["폐기량"]):
            skip.setdefault(row["인쇄소"],i)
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
    elif name in ("relaytime","bike","stage","quiet","crew","rinks"):
        value=[r["이름"] for r in chosen]
    elif name in ("jackets","buoys"):
        key="품번" if name=="jackets" else "지점"
        value=len({r[key] for r in chosen})
    elif name=="rewards":
        value=sum(r["사례비"]*(3 if r["배달"]=="야간" else 1) for r in chosen)
    elif name=="passes":
        value=sum(r["재료비"]*(2 if r["과정"]=="초급" else 1) for r in chosen)
    elif name=="fuel":
        value=sum(200*((max(0,r["주행"]-5)+2)//3) for r in chosen)
    elif name=="strain":
        value=sum(r["실제"]-r["한도"] for r in chosen)
    elif name=="boxes":
        value=sum(r["상자수"]*r["가격"] for r in chosen)
    elif name in {"clay","wool","tents","cook","rental","vouchers","kite","socks","shelter"}:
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
        answer=select(name,x["row"]) if name not in ("brochures","quiet") else None
    else:
        assert x["kind"]=="aggregation"
        base=draft_value(rule,x["rows"])
        try:
            answer=expect(name,x["rows"])["value"]
        except ValueError:
            answer=None
    assert base==x["predicted"] and base!=x["required"],x
    return dict(valid=answer is not None and x["required"]==answer,kind=x["kind"],reference=answer)

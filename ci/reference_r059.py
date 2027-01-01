"""Independent scoring rules for the frozen R059 requests. No engine imports."""
from statistics import median
from reference_r055 import draft_matches,draft_value as old_value

# Row-by-row readings. Both ID and value are part of every answer.
def select(k,r):
    if k=="pedal":
        return r["잠금"]=="확인" and r["이용"]>90
    if k=="star":
        return r["종류"]!="시험" and (r["구름"]<=20 or r["위치"]=="산정")
    if k=="comic":
        return r["지각"]==0 and r["교정"]=="완료"
    if k=="pump":
        return r["조치"]!="교체" and r["측정"]>r["허용"]
    if k=="feed":
        return r["급여량"]<r["계획"]
    if k=="weaveclub":
        return r["접수상태"]!="취소" and r["모양"] in ("새","나비")
    if k=="lottery":
        return r["당첨"]=="확정"
    if k=="puzzle":
        return r["난이도"] in ("중급","고급") and r["풀이"]<45
    if k=="mosaic":
        return r["색수"]>=7 and r["전시"]=="본관"
    if k=="survey":
        return r["동의"] in ("찬성","유보") and r["회차"]!="재등록"
    if k=="storehouse":
        return r["품질"]=="정품" and 14<=r["보관"]<22
    if k=="solo":
        return r["배역"]=="독창"
    if k=="elevator":
        return r["운행"]=="심야" and r["적재"]==r["최대치"]
    if k=="grocery":
        return r["분류"]=="과채"
    if k=="bonus":
        return r["출근"]>=18 and r["인사"]!="휴직"
    if k=="shelving":
        return r["검사"] not in {"파손","오염"}
    if k=="judo":
        return r["승급"]=="통과" and r["경력"]>=2
    if k=="notice":
        return not 5<=r["문의"]<10
    if k=="paint":
        return r["발색"]=="약함" or r["건조"]>25
    if k=="kite":
        return r["작동"]!="고장" and 1<=r["비행"]<=3
    if k=="cargo":
        return r["priority"] in {"High","Express"} and r["delivery"]!="delayed"
    if k=="bamboo":
        return r["shoots"]>3 and r["zone"]=="East"
    if k=="dye":
        return r["volume"]>=60 and r["quality"]!="spoiled"
    if k=="batteries":
        return r["cycles"]<15 and r["status"]!="retired"
    if k in ("lanes","dancers","press","parking","parks","tools"):
        return True
    if k=="schools":
        return r["출전"]=="확정"
    if k=="sieve":
        return r["검수"]!="폐기"
    if k=="iris":
        return r["재배"]=="온실"
    if k=="totals":
        return r["입금액"]>r["반환액"]
    if k=="ribbons":
        return r["재단"]=="정상"
    if k=="weave":
        return r["바탕"]=="삼베" and r["폭"]>=52
    if k=="ferry":
        return r["노선"] in ("꽃섬","달섬") and r["운항"]!="점검"
    if k=="orchid":
        return r["키"]<=31 and r["꽃색"]=="흰색"
    if k=="monitor":
        return r["밝기"]<330 and r["공정"]!="철수"
    if k=="piano":
        return r["연습"]>35 or r["과제"]=="우수"
    if k=="racing":
        return r["소요"]<r["제한"] and r["판정"]=="정식"
    if k=="roof":
        return 3<=r["파손"]<=9
    if k=="tape":
        return r["보존"] in ("양호","보통")
    if k=="locker":
        return r["기간"]=="연장"
    if k=="sketch":
        return r["제출"]=="완료" and r["채점"]>=62
    if k=="taxi":
        return r["차종"]=="전기" and r["운행거리"]>17
    if k=="stove":
        return r["연료"]=="장작"
    if k=="flight":
        return r["구분"]!="시험"
    raise ValueError(k)


NAMES={"comic","puzzle","bonus","judo","piano","sketch","score"}
COUNT={"star","pump","mosaic","survey","elevator","notice","cargo","orchid","racing"}
DISTINCT={"lottery":"추첨자","dye":"batches","tape":"기획자"}
TOTAL={"pedal":"추가료","feed":"보충량","weaveclub":"길이","storehouse":"단가","shelving":"부피",
       "kite":"전지","batteries":"charge","tailor":"매출","boatclub":"기록","weave":"길이",
       "ferry":"승객","roof":"보수액","taxi":"충전비","violin":"평점"}
TRIM={"tailor":("직원",min,2),"boatclub":("동아리",max,1),"violin":("연주자",max,1)}
GROUP={"lanes":("노면","통과",median),"schools":("학교","이름",len),
       "iris":("색깔","가격",max),"parks":("공원","수거량",sum)}


def expect(k,batch):
    if k=="score":
        ids=sorted(range(1,len(batch)+1),key=lambda i:-batch[i-1]["독서량"])[:3]
    elif k in TRIM:
        field,which,n=TRIM[k]
        ids=list(range(1,len(batch)+1))
        for group in {r[field] for r in batch}:
            for _ in range(n):
                among=[i for i in ids if batch[i-1][field]==group]
                if among:
                    ids.remove(which(among,key=lambda i:batch[i-1][TOTAL[k]]))
    else:
        ids=[i for i,r in enumerate(batch,1) if select(k,r)]
    chosen=[batch[i-1] for i in ids]
    if k in TOTAL:
        value=sum(r[TOTAL[k]] for r in chosen)
    elif k in NAMES:
        value=[r["이름"] for r in chosen]
    elif k=="bamboo":
        value=[r["names"] for r in chosen]
    elif k in COUNT:
        value=len(chosen)
    elif k in DISTINCT:
        value=len(set(r[DISTINCT[k]] for r in chosen))
    elif k in ("paint","monitor"):
        value=ids.copy()
    elif k in GROUP:
        group,field,reducer=GROUP[k]
        value={}
        for v in {r[group] for r in chosen}:
            value[v]=reducer([r[field] for r in chosen if r[group]==v])
    elif k in ("solo","locker"):
        value=max(r[{"solo":"호흡","locker":"사용일"}[k]] for r in chosen)
    elif k in ("grocery","stove"):
        value=min(r[{"grocery":"단가","stove":"예열"}[k]] for r in chosen)
    elif k=="dancers":
        value=sum(r["수당"]*(3 if r["순서"]=="개막" else 1) for r in chosen)
    elif k=="press":
        value=sum(r["적립"]*(2 if r["누적"]>=400 else 1) for r in chosen)
    elif k=="tools":
        value=sum(r["정비료"]*(3 if r["파손"]=="심각" else 1) for r in chosen)
    elif k in ("sieve","flight"):
        value=median(r[{"sieve":"굵기","flight":"고도"}[k]] for r in chosen)
    elif k=="parking":
        value=500*sum((max(0,r["머문"]-30)+9)//10 for r in chosen)
    elif k=="totals":
        value=sum(r["입금액"]-r["반환액"] for r in chosen)
    elif k=="ribbons":
        value=sum(r["길이"]*r["폭"] for r in chosen)
    else:
        raise ValueError(k)
    return dict(value=value,selected=ids)

def draft_value(rule,batch):
    if rule["mode"]=="median":
        values=[r[rule["target"]] for r in batch if draft_matches(rule,r)]
        return median(values) if values else None
    return old_value(rule,batch)


def witness(name,result):
    audit=result["policy"].get("audit",{})
    x=audit.get("counterexample")
    if not x or result["policy"].get("reading"):
        return None
    rule=result["proposal"]
    assert audit["decision"]=="refuted" and rule==audit["proposal"]
    if x["kind"]=="selection":
        base=draft_matches(rule,x["row"])
        answer=select(name,x["row"]) if name not in TRIM and name!="score" else None
    else:
        assert x["kind"]=="aggregation"
        base=draft_value(rule,x["rows"])
        try:
            answer=expect(name,x["rows"])["value"]
        except ValueError:
            answer=None
    assert base==x["predicted"] and base!=x["required"],x
    return dict(valid=answer is not None and x["required"]==answer,kind=x["kind"],reference=answer)

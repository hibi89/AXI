"""Task semantics for scoring R055 only. No import of the solver or its parser."""
from statistics import median

# Each selector is a direct reading of one locked job; data are typed upstream.
# Lists keep original positions. The numeric tests below do not inspect proposals.
def select(name,r):
    if name=="reef":
        return r["수심"]<=12 and r["잠수구역"]=="근해"
    if name=="radio":
        return r["편성"]!="재방" and r["장르"] in {"동요","국악"}
    if name=="lantern":
        return r["풍등"]>2 and r["동의"]=="확인"
    if name=="vine":
        return r["길이"]>r["지지대"]
    if name=="luggage":
        return r["위치"]!="반송" and (r["크기"]=="대형" or r["무게"]>=18)
    if name=="bell":
        return r["재질"]=="청동"
    if name=="club":
        return r["파트"]=="현악" and r["출석"]>=5
    if name=="turbine":
        return r["공정"]!="정비" and r["발전량"]<r["목표"]
    if name=="mint":
        return r["발아"]<=6 and r["등급"]=="상"
    if name=="film":
        return r["상영"]<=25
    if name=="dock":
        return r["출항"]=="확정"
    if name=="quilt":
        return r["접수"]!="반품" and r["무늬"] in {"달","별"}
    if name=="trail":
        return r["걸음"]>=7000 or r["산책"]>50
    if name=="bake":
        return 8<=r["예열"]<14
    if name=="play":
        return r["역할"]=="주연" and r["대사"]<r["배정"]
    if name=="tent":
        return r["예약"]<4
    if name=="postcard":
        return r["주소지"] in {"산간","섬"} and r["우표"]>=2 and r["검토"]!="보류"
    if name=="archive":
        return r["경로"]!="기증" and r["열람"]<3
    if name=="tatami":
        return r["면적"]==10
    if name=="snow":
        return r["강설"]<=9
    if name=="show":
        return r["방식"]!="초청" and (r["예매"]=="매진" or r["관객"]>r["정원"])
    if name=="relay":
        return r["완주"]=="성공" and r["시간"]<=80
    if name=="key":
        return r["grade"] in ("Gold","Silver") and r["state"]!="expired"
    if name=="freight":
        return r["crates"]>11 and r["condition"]!="damaged"
    if name=="prints":
        return r["pages"]>=75 and r["type"]=="Art"
    if name=="bakery":
        return r["판매"]!="중단" and r["주문"]>r["재고"]
    if name=="seed":
        return r["품종"]=="자운" and 20<=r["수확"]<=30
    if name=="book":
        return r["작업"]=="완료"
    if name=="boat":
        return r["출항"]!="결항"
    if name in ("studio","parcel"):
        return True
    raise ValueError(name)


TOTAL={"radio":"송출","turbine":"손실액","bake":"전력","tent":"잔여","postcard":"인쇄비",
       "tatami":"제작비","snow":"제설비","prints":"ink","seed":"가격"}
DISTINCT={"film":"감독","archive":"소장처","freight":"ports"}
LIST={"lantern","club","trail","relay"}
COUNT={"reef","vine","luggage","mint","play","show","key","bakery","book"}


def expect(name,batch):
    if name=="quiz":
        excluded=set()
        for who in {r["참가자"] for r in batch}:
            _,position=min((r["점수"],i) for i,r in enumerate(batch,1) if r["참가자"]==who)
            excluded.add(position)
        chosen=[i for i in range(1,len(batch)+1) if i not in excluded]
    else:
        chosen=[i for i,row in enumerate(batch,1) if select(name,row)]
    selected=[batch[i-1] for i in chosen]
    if name in COUNT:
        value=len(chosen)
    elif name in TOTAL:
        value=sum(r[TOTAL[name]] for r in selected)
    elif name in LIST:
        value=[r["이름"] for r in selected]
    elif name in DISTINCT:
        value=len({r[DISTINCT[name]] for r in selected})
    elif name=="bell":
        value=min(r["공임"] for r in selected)
    elif name=="dock":
        value=max(r["승선"] for r in selected)
    elif name=="quilt":
        value=chosen.copy()
    elif name=="boat":
        value=median(r["소요"] for r in selected)
    elif name=="studio":
        value={}
        for r in selected:
            value[r["강좌"]]=value.get(r["강좌"],0)+r["접수"]
    elif name=="quiz":
        value=sum(r["점수"] for r in selected)
    elif name=="parcel":
        value=sum(r["운임"]*(2 if r["도착지"]=="섬" else 1) for r in selected)
    else:
        raise ValueError(name)
    return {"selected":chosen,"value":value}


def draft_matches(rule,row):
    def compare(t):
        k,op,v=t
        lhs=row[k]
        rhs=row[v[1:]] if type(v) is str and v.startswith("$") else v
        return {"=":lhs==rhs,"!=":lhs!=rhs,">":lhs>rhs,"<":lhs<rhs,
                ">=":lhs>=rhs,"<=":lhs<=rhs}[op]
    for entry in rule["exclude"]:
        if compare(entry):
            return False
    for entry in rule["all"]:
        if not compare(entry):
            return False
    return len(rule["any"])==0 or any(compare(entry) for entry in rule["any"])


def draft_value(rule,batch):
    key=rule["target"]
    nums=[r[key] if key else i for i,r in enumerate(batch,1) if draft_matches(rule,r)]
    mode=rule["mode"]
    if mode=="count":
        return len(nums)
    if mode=="list":
        return nums
    if mode=="sum":
        return sum(nums)
    if mode=="distinct":
        return len(set(nums))
    if mode=="min":
        return min(nums) if nums else None
    assert mode=="max"
    return max(nums) if nums else None


def witness(name,result):
    audit=result["policy"].get("audit",{})
    x=audit.get("counterexample")
    if not x or result["policy"].get("reading"):
        return None
    rule=result["proposal"]
    assert audit["decision"]=="refuted" and rule==audit["proposal"]
    if x["kind"]=="selection":
        base=draft_matches(rule,x["row"])
        answer=select(name,x["row"]) if name!="quiz" else None
    else:
        assert x["kind"]=="aggregation"
        base=draft_value(rule,x["rows"])
        try:
            answer=expect(name,x["rows"])["value"]
        except ValueError:
            answer=None
    assert base==x["predicted"] and base!=x["required"],x
    return dict(valid=answer is not None and x["required"]==answer,kind=x["kind"],reference=answer)

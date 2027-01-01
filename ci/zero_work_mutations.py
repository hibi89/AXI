"""Adversarial development checks; references use row-wise enumeration."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
import json
from collections import Counter
from random import Random
from axi.zero_work import answer,verify
from zero_work_parity import compare,web_engine


def variants():
    rng=Random(20271131)
    for j in range(360):
        field=rng.choice(["체류","수입","마감","성적","크기","신청량","온도","이동","작업량"])
        n=rng.choice([3,11,83,127,441,1008])
        unit=rng.choice(["분","개","일","점","회","명","원","kg",""])
        mark=rng.choice(["이상","이하","초과","미만","을 넘는","보다 적은","보다 큰","부터","까지","을 넘지 않는"])
        selected={"이상":{0,1},"이하":{-1,0},"초과":{1},"미만":{-1},"을 넘는":{1},"보다 적은":{-1},
                  "보다 큰":{1},"부터":{0,1},"까지":{-1,0},"을 넘지 않는":{-1,0}}[mark]
        values=[0,1,n-1,n,n+1,n+2,n+100]
        rng.shuffle(values)
        data=[{field:str(i)+unit,"구분":rng.choice(["통과","대기"]),"지부":rng.choice(["서부","동부","중앙"]),
               "예산":rng.randrange(1,4000),"코드":rng.choice(["파도","자갈","모래"])} for i in values]
        for i,k in enumerate(("서부","동부","중앙")):
            data[i]["지부"]=k
        data[0]["구분"]="통과"
        data[1]["구분"]="대기"
        words=f"{field}이 {n}{unit}{mark}"
        if mark in ("이상","이하","초과","미만"):
            words+="인"
        mode=rng.randrange(5)
        goal=("기록은 몇 건?", "예산을 합쳐줘.","서로 다른 코드가 몇 개야?",
              "행 목록을 보여줘.", "기록 중 예산 최댓값은?")[mode]
        for branch,q in enumerate([
            words+" "+goal,
            "구분이 통과인 자료 중 "+words+" "+goal,
            words+" "+goal+" 단, 대기는 제외해.",
            "통과이거나 "+words+" "+goal,
            "지부가 서부 또는 동부인 경우, "+words+" "+goal+" 단 대기는 제외.",
        ]):
            ids=[]
            for x,row in enumerate(data):
                b=((values[x]>n)-(values[x]<n)) in selected
                ok=row["구분"]=="통과"
                if (b,ok and b,b and ok,ok or b,row["지부"]!="중앙" and b and ok)[branch]:
                    ids.append(x+1)
            fees=[data[i-1]["예산"] for i in ids]
            wanted=(len(ids),sum(fees),len({data[i-1]["코드"] for i in ids}),ids,max(fees,default=None))[mode]
            yield branch,q,data,(wanted,ids)


def audit():
    counts=Counter()
    reasons=Counter()
    seen=[]
    for branch,q,rows,(wanted,ids) in variants():
        out=answer(q,rows)
        if out["status"]=="SOLVED":
            assert verify(q,rows,out)
            code="correct" if (out["value"],out["selected"])==(wanted,ids) else "wrong"
        else:
            code="required_hold" if wanted is None and out["reason"]=="empty" else "deferred"
        counts[code]+=1
        if code in ("deferred","wrong"):
            tag=(code,out.get("reason"))
            if reasons[str(tag)]<4:
                seen.append(dict(i=branch,q=q,code=code,reason=out.get("reason"),
                    got=out.get("selected"),wanted=ids))
            reasons[str(tag)]+=1
    print("R001 "+json.dumps(dict(case="mutation",os=sys.platform,counts=counts,reasons=reasons,sample=seen)))
    if "--strict" in sys.argv:
        assert not counts["wrong"] and not counts["deferred"]


if __name__=="__main__":
    audit()
    compare(((q,rows,None) for _,q,rows,_ in variants()),web_engine())

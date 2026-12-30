"""Complete clause coverage, no extrapolation from similar text."""
import json
import re
from collections import Counter
from axz_p25 import challenge, bounded, score, fit, corpus, OPTIONS, broader

V = "(?:거래처|업체|공급사|판매처|협력사|가맹점)"
R = "(?:전표|증빙|영수증)번호"
SUFFIX = "(?:줘|주세요|주십시오|줘요)"
INTENTS = {
    "vendor_receipt":[V+"별로"+R+"가같은건끼리만합쳐"+SUFFIX,
                      R+"만같아도"+V+"가다르면나눠서계산해"+SUFFIX,
                      V+"마다"+R+"가겹칠때두건으로처리해"],
    "receipt":["전체"+V+"에서"+R+"기준으로만중복을제거해"+SUFFIX,
               R+"만같으면"+V+"에관계없이하나로처리해"],
    "CHOOSE":["(?:정산)?중복(?:을|된증빙을|거래를|데이터를)?정리해"+SUFFIX,
              "겹치는전표를합쳐"+SUFFIX]
}


def strict(text):
    rule = broader(text)
    if rule!="HOLD":
        return rule
    if type(text) is not str or len(text)>512:
        return "HOLD"
    cleaned = text.replace(" ","").removesuffix(".")
    # A possible ambiguous reading is never sufficient to draft a change.
    if re.fullmatch(V+"마다"+R+"가겹칠때두건으로처리해",cleaned):
        return "CHOOSE"
    matches = [y for y,patterns in INTENTS.items() if any(re.fullmatch(p,cleaned) for p in patterns)]
    return matches[0] if len(matches)==1 else "HOLD"


def held():
    cases = []
    for v in ("거래처","업체","공급사","가맹점"):
        for name in ("영수증","전표","증빙"):
            r = name+" 번호"
            a = f"{v}별로 {r}가 같은 건끼리만 합쳐 주십시오"
            b = f"전체 {v}에서 {r} 기준으로만 중복을 제거해 줘요"
            cases.extend([(a,"vendor_receipt"),(b,"receipt"),
                         (f"{v}가 다를 때는 같은 {r}도 별개로 봐 줘","vendor_receipt"),
                         (f"같은 {r}라면 {v}를 따지지 않고 한 번만 집계해","receipt")])
            for text in (a,b):
                for modifier in (" 대신 이번 달만"," 다만 외상은 따로"," 그리고 저장해",
                                 "라는 말이 맞아?"," 단 부가세는 무시해"," 내일 다시"," 말고 보류해"):
                    cases.append((text+modifier,"HOLD"))
    from axz_p24 import examples,fresh
    assert not {t for t,_ in cases}&{t for t,_ in examples()+fresh()+corpus()+challenge()}
    assert len(set(t for t,y in cases))==len(cases)
    return cases


def run():
    model = fit()
    for group,data in [("prior",corpus()+challenge()),("held",held())]:
        for method in ("bounded","strict"):
            counts = Counter()
            for text,y in data:
                pred = strict(text) if method=="strict" else bounded(text,score(model,text))
                counts[y+"->"+pred] += 1
            wrong = sum(counts[y+"->"+a] for y in OPTIONS+("HOLD","CHOOSE") for a in OPTIONS if a!=y)
            print("LAB_RESULT "+json.dumps(dict(method=group+"_"+method,tested=len(data),
                  missed=wrong,noisy=counts["HOLD->CHOOSE"],counts=counts,
                  direct=sum(counts[y+"->"+y] for y in OPTIONS)),sort_keys=True))

"""Constrained Korean request interpretation for the two reviewed identities."""
import json
import re
import unicodedata
from axi.repair import REQUESTS
from axi.task import digest
from axz_p14 import decide
from axz_p15 import fixed

CANON = {v:k for k,v in REQUESTS.items()}
V = r"(?:거래처|업체|공급사)"
R = r"(?:전표|영수증|증빙)번호"
END = r"(?:줘|주세요|주십시오|줘요)"
DROP = r"중복(?:을)?(?:빼|제거해)"
SCOPES = {
    "vendor_receipt":[V+r"(?:마다|별로)"+R+r"를따로세"+END,
        V+r"(?:와|과)"+R+r"가(?:모두|둘다)같을때만중복으로처리해"+END],
    "receipt":[r"(?:회사전체에서|전사에서|전사기준으로)"+R+r"만으로"+DROP+END],
    "CHOOSE":[DROP+END, R+r"(?:의)?"+DROP+END]
}


def classify(request):
    if not isinstance(request,str) or len(request)>512:
        return "HOLD"
    text = unicodedata.normalize("NFC",request)
    if any(unicodedata.category(c).startswith("C") for c in text):
        return "HOLD"
    text = text.replace(" ","").removesuffix(".")
    for ident,patterns in SCOPES.items():
        if any(re.fullmatch(pattern,text) for pattern in patterns):
            return ident
    return "HOLD"


def interpret(spec):
    intent = classify(spec["request"])
    if intent=="CHOOSE":
        return dict(status="CHOOSE",question="거래처가 달라도 전표 번호가 같으면 한 건인가요?")
    if intent=="HOLD":
        return dict(status="HOLD")
    result = decide(dict(spec,request=CANON[intent]))
    if result["status"]=="REVIEW":
        result["ticket"] = digest([spec,intent,result["ticket"]])
    return result


def naive(spec):
    text = spec["request"]
    if re.search(V,text):
        return "REVIEW"
    if "전사" in text or "회사" in text:
        return "NO_CHANGE"
    return "CHOOSE" if "중복" in text else "HOLD"


def evaluate(examples):
    assert len(set(t for t,y in examples))==len(examples)
    for name,method in [("literal",lambda s:decide(s)["status"]),("keyword",naive),
                        ("grammar",lambda s:interpret(s)["status"])]:
        wrong, abstained, errors = [],[],[]
        counts = {}
        for text,expected in examples:
            actual = method(dict(fixed(),request=text))
            key = expected+"->"+actual
            counts[key] = counts.get(key,0)+1
            if actual!=expected:
                errors.append([text,expected,actual])
                if actual in ("REVIEW","NO_CHANGE"):
                    wrong.append(text)
                elif expected in ("REVIEW","NO_CHANGE"):
                    abstained.append(text)
        print("LAB_RESULT "+json.dumps(dict(method=name,tested=len(examples),missed=len(wrong),
              abstained=len(abstained),correct=len(examples)-len(errors),counts=counts,
              errors=errors[:4]),sort_keys=True))


def examples():
    pairs = []
    for who in ("거래처","업체","공급사"):
        for field in ("전표","영수증","증빙"):
            for suffix in ("줘","주세요"):
                text = f"{who}마다 {field} 번호를 따로 세 {suffix}"
                pairs.extend([(text,"REVIEW"),(text+" 말고 전송해 줘","HOLD")])
            pairs.append((f"{who}마다 {field} 번호를 따로 세지 마","HOLD"))
    for field in ("전표","영수증","증빙"):
        for suffix in ("줘","주세요"):
            pairs.extend([(f"회사 전체에서 {field} 번호만으로 중복을 빼 {suffix}","NO_CHANGE"),
                          (f"{field} 번호 중복을 제거해 {suffix}","CHOOSE")])
    pairs.extend([("중복을 빼 줘","CHOOSE"),("삭제해 줘","HOLD"),
                  ("거래처와 전표 번호가 모두 같을 때만 중복으로 처리해 줘","REVIEW"),
                  ("거래처마다 전표 번호를 따로 세 줘?","HOLD")])
    return pairs


def run():
    evaluate(examples())

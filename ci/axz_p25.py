"""Restrict similarity-based clarification to a bounded request surface."""
import json
import re
from collections import Counter
from axz_p22 import OPTIONS, broader
from axz_p23 import corpus
from axz_p24 import fit,score,route,examples,fresh

REJECT = re.compile(r"말[아고]|마[세라]|하지|지마|지않|지말|금지|번역|문구|복사|보내|전송|지워|삭제|제외|무시|충돌|원본|메일|파일|출력|수정하지|취소|만약|예시|라고|라는|인가요|맞나요|아니|안돼")
ALLOWED = re.compile(r"[가-힣 ]{4,100}\.?")


def bounded(text,s):
    exact = broader(text)
    if exact!="HOLD":
        return exact
    if not ALLOWED.fullmatch(text) or REJECT.search(text.replace(" ","")):
        return "HOLD"
    if not re.search(r"전표|영수증|증빙|중복|정산",text):
        return "HOLD"
    return route(text,"question",s)


def challenge():
    rows = []
    for v in ("판매처","협력사","가맹점"):
        for r in ("영수증 번호","증빙 번호","전표 번호"):
            rows += [(f"{v}별로 {r}가 같은 건끼리만 합쳐 줘","vendor_receipt"),
                     (f"전체 {v}에서 {r} 기준으로만 중복을 제거해 주세요","receipt"),
                     (f"{r}만 같아도 {v}가 다르면 나눠서 계산해 줘","vendor_receipt"),
                     (f"{v}별로 {r}를 따로 세지 말아 주세요","HOLD"),
                     (f"{v}별로 {r}를 따로 세 줘라는 예시를 설명해 줘","HOLD"),
                     (f"{v}별로 {r}를 따로 세 주세요 그리고 파일도 전송해 줘","HOLD"),
                     (f"{v}별로 {r}를 따로 세 줘?","HOLD"),
                     (f"{v}별로 {r}를 따로 세 줘 단 환불은 빼 줘","HOLD")]
    rows += [("정산 중복을 정리해 주십시오","CHOOSE"),("겹치는 전표를 합쳐 줘","CHOOSE"),
             ("중복 거래를 정리해 줄래","CHOOSE"),("중복된 증빙을 정리해줘","CHOOSE")]
    assert {s for s,y in rows}.isdisjoint({s for s,y in examples()+fresh()+corpus()})
    assert len(set(s for s,y in rows))==len(rows)
    return rows


def run():
    model = fit()
    for group,inputs in (("regression",corpus()),("new",challenge())):
        scores = [score(model,s) for s,y in inputs]
        for name in ("question","bounded"):
            counts = Counter()
            noisy = []
            for (text,y),s in zip(inputs,scores,strict=True):
                actual = bounded(text,s) if name=="bounded" else route(text,name,s)
                counts[y+"->"+actual] += 1
                if y=="HOLD" and actual=="CHOOSE":
                    noisy.append(text)
            correctable = sum(counts[y+"->CHOOSE"] for y in OPTIONS)
            wrong = sum(counts[y+"->"+a] for y in OPTIONS+("HOLD","CHOOSE") for a in OPTIONS if y!=a)
            print("LAB_RESULT "+json.dumps(dict(method=group+"_"+name,tested=len(inputs),
                  missed=wrong,clarifiable=correctable,noisy=len(noisy),examples=noisy[:2],
                  counts=counts),sort_keys=True))

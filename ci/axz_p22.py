"""Contrast a broader grammar with one explicit clarification in a settlement UI."""
from itertools import combinations_with_replacement
import json
import re
from axz_p20 import classify, V, R, END, examples, interpret
from axz_p21 import fresh
from axz_p15 import fixed
from axi.backend import apply, compile_plan
from axi.task import digest

PATTERNS = {
 "vendor_receipt":[V+r"가다르면"+R+r"가같아도별건으로잡아"+END,
        R+r"가같아도다른"+V+r"건은각각계산해"+END,
        r"중복기준을"+V+r"(?:와|과)"+R+r"의조합으로바꿔"+END,
        r"같은"+V+r"안에서만같은"+R+r"를하나로합쳐"+END,
        V+r"(?:랑|이랑)"+R+r"둘다같아야중복으로봐"+END],
 "receipt":[V+r"구분없이"+R+r"가같으면한건으로세"+END,
        V+r"(?:와|과)무관하게"+R+r"만비교해서중복을제거해"+END,
        r"회사가달라도"+R+r"만같으면중복으로처리해"+END,
        V+r"는무시하고"+R+r"하나만중복기준으로써"+END,
        r"모든"+V+r"를통틀어같은"+R+r"는한번만계산해"+END,
        V+r"별로나누지말고"+R+r"만보고중복을빼"+END],
 "CHOOSE":[r"중복을정리해"+END,r"지난번처럼정산중복빼"+END,
        r"이중으로잡힌항목을합쳐"+END,r"중복전표한번씩만세"+END,
        r"중복건정리부탁해",r"겹치는영수증정리해"+END]
}
OPTIONS = ("receipt","vendor_receipt")


def broader(text):
    rule = classify(text)
    if rule!="HOLD" or type(text) is not str or len(text)>512:
        return rule
    cleaned = text.replace(" ","").removesuffix(".")
    return next((k for k,ps in PATTERNS.items() if any(re.fullmatch(p,cleaned) for p in ps)),"HOLD")


def witness():
    candidates = [dict(vendor=v,receipt="001",cents=100) for v in ("가","나")]
    for length in (1,2):
        for items in combinations_with_replacement(candidates,length):
            outcomes = []
            for rule in OPTIONS:
                spec = dict(rows=list(items),identity=rule,conflict="hold")
                outcomes.append(apply(spec,compile_plan(spec)))
            if outcomes[0]!=outcomes[1]:
                return dict(rows=list(items),answers=outcomes)
    raise RuntimeError("missing distinguishing example")


def ask(snapshot):
    example = witness()
    return dict(question="같은 전표 번호를 서로 다른 거래처가 썼습니다. 어느 계산이 맞나요?",
                example=example,reference=digest([snapshot,example]),effects=[])


def answer(snapshot,ref,choice):
    if type(choice) is not int or choice not in (0,1) or ref!=ask(snapshot)["reference"]:
        return "HOLD"
    return OPTIONS[choice]


def run():
    for name,inputs in [("development",examples()),("adapted",fresh())]:
        goals = {"REVIEW":"vendor_receipt","NO_CHANGE":"receipt","HOLD":"HOLD","CHOOSE":"CHOOSE"}
        correct,wrong,asked,resolved = 0,0,0,0
        for text,label in inputs:
            actual = broader(text)
            expected = goals[label]
            correct += int(actual==expected)
            wrong += int(actual in OPTIONS and actual!=expected)
            # Only explicit clarification, never make the label available to the parser.
            if classify(text)=="CHOOSE" or (classify(text)=="HOLD" and actual in OPTIONS+("CHOOSE",)):
                asked += 1
                spec = dict(fixed(),request=text)
                q = ask(spec)
                assert len(q["example"]["rows"])==2 and [a["count"] for a in q["example"]["answers"]]==[1,2]
                for value in (None,False,-1,2,"1"):
                    assert answer(spec,q["reference"],value)=="HOLD"
                assert answer(dict(spec,revision=2),q["reference"],0)=="HOLD"
                for choice in (0,1):
                    assert answer(spec,q["reference"],choice)==OPTIONS[choice]
                if expected in OPTIONS:
                    resolved += int(answer(spec,q["reference"],OPTIONS.index(expected))==expected)
        print("LAB_RESULT "+json.dumps(dict(method=name,correct=correct,tested=len(inputs),missed=wrong,
               questions=asked,simulated_recovered=resolved,witness=witness()),sort_keys=True))

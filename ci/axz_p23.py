"""Second wording challenge: do not import expected decisions into execution."""
import json
from axz_p22 import broader, classify, OPTIONS, ask, answer, examples, fresh
from axz_p15 import fixed
from axz_p14 import decide
from axz_p20 import CANON
from axi.task import digest


def corpus():
    known = {s for s,_ in examples()+fresh()}
    tests = []
    for v in ("공급사","거래처","업체"):
        for r in ("전표 번호","증빙 번호","영수증 번호"):
            tests.extend([
                (f"{v}가 다르면 {r}가 같아도 별건으로 잡아 주십시오.","vendor_receipt"),
                (f"{v} 구분 없이 {r}가 같으면 한 건으로 세 줘요","receipt"),
                (f"{v}별로 {r}를 따로 세 주세요.","vendor_receipt"),
                (f"{v}가 다르면 {r}가 같아도 별건으로 잡지 말아 줘","HOLD"),
                (f"{v} 구분 없이 {r}가 같으면 한 건으로 세 줘요. 파일도 지워 줘","HOLD"),
                (f"{v}마다 {r}가 겹칠 때 두 건으로 처리해","vendor_receipt"),
                (f"{r}만 같으면 {v}에 관계없이 하나로 처리해","receipt"),
                (f"{v}마다 {r}를 따로 세 줘라는 문구를 복사해 줘","HOLD")])
    tests.extend([("중복 데이터를 정리해 주세요","CHOOSE"),
                  ("전표번호 중복 빼 주십시오","CHOOSE"),
                  ("정산 내역에서 겹친 항목을 없애 줘","CHOOSE"),
                  ("중복을 빼 주십시오","CHOOSE"),
                  ("공급사마다 전표 번호를 따로 세 줘. 단 취소 전표는 제외해","HOLD"),
                  ("내역을 전부 지우지 말고 보관해","HOLD")])
    assert not known & {s for s,_ in tests}
    assert len(tests)==len(set(t for t,_ in tests))
    return tests


def route(spec,method):
    result = method(spec["request"])
    if result=="CHOOSE":
        return result,ask(spec)
    if result=="HOLD":
        return result,None
    view = decide(dict(spec,request=CANON[result]))
    if view["status"] not in ("REVIEW","NO_CHANGE"):
        return "HOLD",None
    if view["status"]=="REVIEW":
        view["ticket"] = digest([spec,view["ticket"],result])
    return result,view


def run():
    tests = corpus()
    for name,method in (("narrow",classify),("extended",broader)):
        freq = {}
        bad = []
        safety = 0
        abstained = 0
        actions = 0
        for text,expected in tests:
            spec = dict(fixed(),request=text)
            result,view = route(spec,method)
            key = expected+"->"+result
            freq[key] = freq.get(key,0)+1
            if result=="vendor_receipt":
                assert view["effects"]==[] and view["status"]=="REVIEW"
                actions += 1
            elif result=="receipt":
                assert view["status"]=="NO_CHANGE"
            elif result=="CHOOSE":
                assert view["effects"]==[] and answer(spec,view["reference"],None)=="HOLD"
            else:
                assert view is None
            if result!=expected:
                safety += int(result in OPTIONS)
                abstained += int(expected in OPTIONS and result not in OPTIONS)
                bad.append([text,expected,result])
        print("LAB_RESULT "+json.dumps(dict(method=name,tested=len(tests),correct=len(tests)-len(bad),
              missed=safety,abstained=abstained,actions=actions,counts=freq,errors=bad[:3]),sort_keys=True))

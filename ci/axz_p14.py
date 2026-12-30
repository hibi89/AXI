"""Offline review state machine. The caller supplies a decision, never executable code."""
from copy import deepcopy
import json
from axi.repair import REQUESTS
from axi.task import digest
from axz_p30 import propose_family as propose, identify as inspect_shape
from axz_p13 import SOURCE, TARGET, FIELDS

REQUEST = "거래처마다 전표 번호를 따로 세 줘"


def decide(snapshot):
    if type(snapshot) is not dict or set(snapshot)!={"source","fields","request","project","revision"}:
        return {"status":"HOLD","reason":"snapshot"}
    if type(snapshot["project"]) is not str or not snapshot["project"] or (
          type(snapshot["revision"]) is not int or snapshot["revision"]<1):
        return {"status":"HOLD","reason":"context"}
    request = snapshot["request"]
    if type(request) is not str or len(request)>512:
        return {"status":"HOLD","reason":"request"}
    text = " ".join(request.strip().rstrip(".").split())
    if text=="중복을 빼 줘":
        return {"status":"CHOOSE","reason":"missing_identity"}
    if text not in REQUESTS:
        return {"status":"HOLD","reason":"unsupported"}
    source,fields = snapshot["source"],snapshot["fields"]
    if type(source) is not str or len(source)>8192:
        return {"status":"HOLD","reason":"size"}
    try:
        source.encode("utf8")
    except UnicodeEncodeError:
        return {"status":"HOLD","reason":"encoding"}
    if not inspect_shape(source,fields):
        return {"status":"HOLD","reason":"shape"}
    if REQUESTS[text]=="receipt":
        return {"status":"NO_CHANGE","reason":"already_receipt"}
    candidate = propose(source,fields)
    if candidate["decision"]!="DRAFT":
        return {"status":"HOLD","reason":"shape"}
    return dict(status="REVIEW",ticket=digest([snapshot,candidate]),patch=candidate["patch"],
                candidate=candidate["source"],effects=[])


def complete(snapshot,decision,ticket):
    if decision=="cancel":
        return dict(status="CANCELLED")
    current = decide(snapshot)
    if current["status"]!="REVIEW":
        return dict(status=current["status"])
    if decision!="approve" or ticket!=current["ticket"]:
        return dict(status="HOLD")
    # Only a new in-memory value. No file system or model privileges.
    return dict(status="COPY",content=current["candidate"])


def run():
    base = dict(source=SOURCE,fields=FIELDS,request=REQUEST,project="B",revision=1)
    fixed = deepcopy(base)
    review = decide(base)
    assert review["status"]=="REVIEW" and review["effects"]==[]
    ticket = review["ticket"]
    changes = {"source":dict(source="# changed\n"+SOURCE),
        "project":dict(project="A"),"revision":dict(revision=2),
        "mapping":dict(fields=dict(FIELDS,vendor="회사")),
        "ambiguous":dict(request="중복을 빼 줘"),
        "outside":dict(request="파일 전송해 줘"),
        "none":dict(request="회사 전체에서 전표 번호만으로 중복을 빼 줘"),
        "bad_source":dict(source=SOURCE+"\ud800"),"flag":dict(revision=True),
        "extra":dict(automatic=True)}
    results = {}
    for name,delta in changes.items():
        actual = complete(dict(base,**delta),"approve",ticket)
        expected = {"ambiguous":"CHOOSE","none":"NO_CHANGE"}.get(name,"HOLD")
        assert actual==dict(status=expected)
        results[name] = actual["status"]
    for action in ("cancel","skip","approve"):
        check = complete(base,action,None)
        assert check==dict(status="CANCELLED" if action=="cancel" else "HOLD")
        results[action+"_no_ticket"] = check["status"]
    review["candidate"]="caller mutation"
    assert complete(base,"approve",ticket)==dict(status="COPY",content=TARGET)
    assert base==fixed
    print("LAB_RESULT "+json.dumps(dict(method="review",tested=len(results)+1,missed=0,
          states=results,approved_copy=digest(TARGET)),sort_keys=True))

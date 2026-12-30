"""Offline time-window review. Pure data, no model, clock, files or code execution."""
import hashlib
import json
import re
import sys

OPS = {"개수":"count","합계":"sum","목록":"keep","존재 여부":"any"}
RULES = [(a,b) for a in (False,True) for b in (False,True)]
VERSION = "axi.window.review.v1"


def require(ok):
    if not ok:
        raise ValueError("invalid request")


def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)


def digest(x):
    return hashlib.sha256(canonical(x).encode("ascii")).hexdigest()


def parse(raw):
    def unique(pairs):
        require(len(dict(pairs))==len(pairs))
        return dict(pairs)
    require(len(raw)<=65536)
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique)


def scope(data):
    require(type(data) is dict and {"request","input"}<=data.keys()<=
            {"request","input","answers","prior"})
    message = data["request"]
    require(type(message) is str and len(message)<=128)
    m = re.fullmatch(r"최근 구간의 (개수|합계|목록|존재 여부)(?:을|를)? ?(?:구해 줘|확인해 줘)(?:[.] 시작 (포함|제외), 끝 (포함|제외))?[.]?",message)
    require(m is not None)
    op = OPS[m[1]]
    explicit = (m[2]=="포함",m[3]=="포함") if m[2] else None
    x = data["input"]
    require(type(x) is dict and set(x)=={"times","end","width","unit"})
    require(x["unit"] in ("초","분","일"))
    require(type(x["times"]) is list and len(x["times"])<=512)
    require(all(type(n) is int and abs(n)<=10**12 for n in [*x["times"],x["end"],x["width"]]))
    require(x["width"]>0)
    return op,explicit,x


def result(op,rule,x):
    a,b = rule
    hi = x["end"]
    lo = hi-x["width"]
    seq = [n for n in x["times"] if (n>=lo if a else n>lo) and (n<=hi if b else n<hi)]
    if op=="count":
        return len(seq)
    if op=="sum":
        return sum(seq)
    if op=="keep":
        return seq
    require(op=="any")
    return len(seq)>0


def examine(data):
    op,explicit,x = scope(data)
    prior = data.get("prior")
    known = None
    if "prior" in data:
        require(type(prior) is dict and set(prior)=={"version","unit","op","bounds"})
        require(prior["version"]==VERSION and prior["unit"]==x["unit"] and prior["op"]==op)
        require(type(prior["bounds"]) is list and len(prior["bounds"])==2
                and all(type(v) is bool for v in prior["bounds"]))
        known = tuple(prior["bounds"])
    # An earlier card is only a suggestion. It cannot authorize today's boundaries.
    ref = digest([VERSION,data["request"],x,prior])
    if explicit is None:
        if "answers" not in data:
            alternatives = []
            for edge in (5,8):
                probe = dict(times=[edge],end=8,width=3,unit=x["unit"])
                alternatives.append(dict(sample=probe,
                     options=[result(op,(False,False),probe),result(op,(True,True),probe)]))
            return dict(status="CHOOSE",reference=ref,questions=alternatives,
                        prior_bounds=known,effects=[])
        answers = data["answers"]
        require(type(answers) is dict and set(answers)=={"reference","include"})
        if answers["reference"]!=ref:
            return dict(status="HOLD",reason="request_changed",effects=[])
        values = answers["include"]
        require(type(values) is list and len(values)==2 and all(type(v) is bool for v in values))
        rule = tuple(values)
    else:
        require("answers" not in data)
        rule = explicit
    v = result(op,rule,x)
    card = dict(version=VERSION,unit=x["unit"],op=op,bounds=list(rule))
    return dict(status="REVIEW",value=v,card=card,reference=ref,
                prior_match=None if known is None else rule==known,
                evidence=digest([ref,card,v]),effects=[])


def review(raw):
    try:
        return examine(parse(raw))
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):
        return dict(status="HOLD",reason="unsupported_or_invalid",effects=[])


if __name__=="__main__":
    view = review(sys.stdin.buffer.read(65537))
    print(canonical(view))
    raise SystemExit(0 if view["status"]=="REVIEW" else 3)

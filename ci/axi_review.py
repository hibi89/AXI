"""Standalone experimental AXI review, Python 3.11+. JSON on standard input only.

Evaluates three fixed Python AST forms. Never loads or executes submitted code.
No write path, model, network or approval. Inputs and proposals stay in memory.
"""
import ast
from difflib import unified_diff
import hashlib
from itertools import combinations_with_replacement
import json
import re
import sys
import unicodedata


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def parse(raw):
    def unique(items):
        if len(dict(items)) != len(items):
            raise ValueError("duplicate field")
        return dict(items)
    result = json.loads(raw, object_pairs_hook=unique)
    canonical(result)
    return result


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def fields(obj, keys):
    require(type(obj) is dict and set(obj) == set(keys.split()), "contract fields")


def label(s):
    require(isinstance(s, str) and s.strip() and s.strip().upper() != "UNKNOWN",
            "missing or unknown value")


KEYS = {"receipt": ["receipt"], "vendor_receipt": ["vendor", "receipt"]}


def validate_case(case):
    fields(case, "identity conflict rows")
    require(isinstance(case["identity"], str) and case["identity"] in KEYS
            and case["conflict"] == "hold", "policy")
    require(type(case["rows"]) is list and len(case["rows"]) <= 500, "rows")
    for row in case["rows"]:
        fields(row, "vendor receipt cents")
        label(row["vendor"])
        label(row["receipt"])
        require(type(row["cents"]) is int and abs(row["cents"]) <= 10**12, "integer cents")
    return case


def compile_plan(case):
    validate_case(case)
    return {"key": KEYS[case["identity"]].copy(), "duplicate": "once", "conflict": "hold"}


def apply(case, plan):
    validate_case(case)
    fields(plan, "key duplicate conflict")
    require(plan["key"] == KEYS[case["identity"]] and plan["duplicate"] == "once"
            and plan["conflict"] == "hold", "incompatible plan")
    amounts = {}
    for row in case["rows"]:
        key = tuple(row[k] for k in plan["key"])
        if amounts.setdefault(key, row["cents"]) != row["cents"]:
            return {"status": "HOLD", "total_cents": None, "count": None}
    return {"status": "OK", "total_cents": sum(amounts.values()), "count": len(amounts)}


REQUESTS = {
    "거래처마다 전표 번호를 따로 세 줘": "vendor_receipt",
    "거래처와 전표 번호가 모두 같을 때만 중복으로 처리해 줘": "vendor_receipt",
    "회사 전체에서 전표 번호만으로 중복을 빼 줘": "receipt",
}


BASE = """def reconcile(items):
    seen = {}
    for item in items:
        reference = item["ref"]
        if reference in seen and seen[reference] != item["minor"]:
            return ["HOLD", None, None]
        seen[reference] = item["minor"]
    return ["OK", sum(seen.values()), len(seen)]
"""


TEMP = """def reconcile(items):
    seen = {}
    for item in items:
        reference = item["ref"]
        value = item["minor"]
        if reference in seen and seen[reference] != value:
            return ["HOLD", None, None]
        seen[reference] = value
    return ["OK", sum(seen.values()), len(seen)]
"""
DEFAULT = """def reconcile(items):
    seen = {}
    for item in items:
        reference = item["ref"]
        value = item["minor"]
        if seen.setdefault(reference, value) != value:
            return ["HOLD", None, None]
    return ["OK", sum(seen.values()), len(seen)]
"""
FORMS = {"direct":BASE,"amount":TEMP,"default":DEFAULT}
TOKENS = {"reconcile","items","seen","item","reference","value"}


def match(pattern,current,names,fields):
    if type(pattern) is not type(current):
        return False
    if isinstance(pattern,list):
        return len(pattern)==len(current) and all(match(p,c,names,fields) for p,c in zip(pattern,current))
    if isinstance(pattern,ast.AST):
        for attr,part in ast.iter_fields(pattern):
            other = getattr(current,attr)
            if (isinstance(pattern,(ast.Name,ast.FunctionDef,ast.arg))
                    and attr in ("id","name","arg") and part in TOKENS):
                if other in ("len","sum") or names.setdefault(part,other)!=other:
                    return False
            elif isinstance(pattern,ast.Constant) and attr=="value" and part in ("ref","minor","shop"):
                if other!=fields[{"ref":"receipt","minor":"cents","shop":"vendor"}[part]]:
                    return False
            elif not match(part,other,names,fields):
                return False
        return True
    return pattern==current


def identify(source,fields,paired=False):
    if type(source) is not str or len(source)>8192 or type(fields) is not dict:
        return None
    if set(fields)!={"vendor","receipt","cents"} or any(
            type(k) is not str or not k.strip() or not k.isprintable() or len(k)>64 for k in fields.values()):
        return None
    if len(set(fields.values()))!=3:
        return None
    try:
        if len(source.encode())>8192:
            return None
        tree = ast.parse(source)
    except (ValueError,SyntaxError,RecursionError):
        return None
    for family,pattern in FORMS.items():
        if paired:
            pattern = pattern.replace('item["ref"]','(item["shop"], item["ref"])')
        names = {}
        if match(ast.parse(pattern),tree,names,fields) and len(set(names.values()))==len(names):
            rhs = tree.body[0].body[1].body[0].value
            if rhs.lineno==rhs.end_lineno:
                return family,names,rhs
    return None


def propose_family(source,fields):
    before = identify(source,fields)
    if not before:
        return dict(decision="HOLD")
    family,names,rhs = before
    raw = source.encode()
    start = sum(map(len,raw.splitlines(keepends=True)[:rhs.lineno-1]))
    lo,hi = start+rhs.col_offset,start+rhs.end_col_offset
    key = ("("+names["item"]+"["+repr(fields["vendor"])+"], ").encode()+raw[lo:hi]+b")"
    result = (raw[:lo]+key+raw[hi:]).decode()
    after = identify(result,fields,True)
    if not after or after[:2]!=before[:2]:
        return dict(decision="HOLD")
    return dict(decision="DRAFT",family=family,review=digest([fields,source,result]),
                source=result,patch="".join(unified_diff(source.splitlines(True),result.splitlines(True))),
                allowed_effects=[])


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
    if not identify(source,fields):
        return {"status":"HOLD","reason":"shape"}
    if REQUESTS[text]=="receipt":
        return {"status":"NO_CHANGE","reason":"already_receipt"}
    candidate = propose_family(source,fields)
    if candidate["decision"]!="DRAFT":
        return {"status":"HOLD","reason":"shape"}
    return dict(status="REVIEW",ticket=digest([snapshot,candidate]),patch=candidate["patch"],
                candidate=candidate["source"],effects=[])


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


V_EXT = "(?:거래처|업체|공급사|판매처|협력사|가맹점)"
R_EXT = "(?:전표|증빙|영수증)번호"
SUFFIX = "(?:줘|주세요|주십시오|줘요)"
INTENTS = {
    "vendor_receipt":[V_EXT+"별로"+R_EXT+"가같은건끼리만합쳐"+SUFFIX,
                      R_EXT+"만같아도"+V_EXT+"가다르면나눠서계산해"+SUFFIX,
                      V_EXT+"마다"+R_EXT+"가겹칠때두건으로처리해"],
    "receipt":["전체"+V_EXT+"에서"+R_EXT+"기준으로만중복을제거해"+SUFFIX,
               R_EXT+"만같으면"+V_EXT+"에관계없이하나로처리해"],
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
    if re.fullmatch(V_EXT+"마다"+R_EXT+"가겹칠때두건으로처리해",cleaned):
        return "CHOOSE"
    matches = [y for y,patterns in INTENTS.items() if any(re.fullmatch(p,cleaned) for p in patterns)]
    return matches[0] if len(matches)==1 else "HOLD"


def preview(spec,choice=None):
    stop = dict(status="HOLD",effects=[])
    if type(spec) is not dict or set(spec)!={"project","revision","request","source","fields"}:
        return stop
    if type(spec["request"]) is not str or not spec["request"] or len(spec["request"])>512:
        return stop
    project = spec["project"]
    if (type(project) is not str or len(project)>128 or not project.strip()
            or not project.isprintable()):
        return stop
    fields = spec["fields"]
    if type(fields) is not dict or any(type(f) is not str or not f.strip() for f in fields.values()):
        return stop
    # Validate the source and schema before asking a policy question.
    check = decide(dict(spec,request=CANON["receipt"]))
    if check["status"]!="NO_CHANGE":
        return stop
    intent = strict(spec["request"])
    if intent=="CHOOSE":
        if choice is None:
            return dict(status="CHOOSE",**ask(spec))
        if type(choice) is not dict or set(choice)!={"reference","option"}:
            return stop
        intent = answer(spec,choice["reference"],choice["option"])
    elif choice is not None:
        return stop
    if intent not in OPTIONS:
        return stop
    candidate = decide(dict(spec,request=CANON[intent]))
    if candidate["status"] not in ("REVIEW","NO_CHANGE"):
        return stop
    result = dict(status=candidate["status"],identity=intent,effects=[],request=spec["request"])
    if candidate["status"]=="REVIEW":
        result.update(patch=candidate["patch"],candidate=candidate["candidate"])
    result["evidence"] = digest([spec,choice,result])
    return result


def contract_for(spec):
    return dict(project=spec["project"],revision=spec["revision"],mapping=spec["fields"],
                unit="cents",roles={"vendor":"seller","receipt":"receipt","cents":"amount"})


def sample_preview(spec,rows,contract,choice=None):
    stop = dict(status="HOLD",effects=[])
    base = preview(spec)
    if base["status"]=="HOLD":
        return dict(stop,reason="request_or_source")
    if type(rows) is not list or len(rows)>500:
        return dict(stop,reason="rows")
    if not rows:
        return dict(stop,reason="no_observation")
    mapping = spec["fields"]
    normalized = []
    keys = set(mapping.values())
    for index,row in enumerate(rows):
        if type(row) is not dict or not keys.issubset(row):
            return dict(stop,reason="missing_column",index=index)
        value = {k:row[v] for k,v in mapping.items()}
        try:
            validate_case(dict(rows=[value],identity="receipt",conflict="hold"))
        except ValueError:
            return dict(stop,reason="invalid_value",index=index)
        if any(not value[k].isprintable() or value[k]!=value[k].strip()
               for k in ("vendor","receipt")):
            return dict(stop,reason="unverified_label",index=index)
        normalized.append(value)
    if contract is None:
        return dict(status="CHOOSE",reason="confirm_roles_and_unit",effects=[])
    if type(contract) is not dict or digest(contract)!=digest(contract_for(spec)):
        return dict(stop,reason="context_changed")
    if base["status"]=="CHOOSE":
        link = digest([spec,rows,contract,base["reference"]])
        if choice is None:
            return dict(base,reference=link)
        if type(choice) is not dict or choice.get("reference")!=link:
            return dict(stop,reason="question_changed")
        base = preview(spec,dict(choice,reference=base["reference"]))
    elif choice is not None:
        return dict(stop,reason="unexpected_choice")
    if base["status"] not in ("REVIEW","NO_CHANGE"):
        return dict(stop,reason="decision")
    comparison = {}
    for rule in ("receipt",base["identity"]):
        case = dict(identity=rule,rows=normalized,conflict="hold")
        comparison[rule] = apply(case,compile_plan(case))
    summary = dict(before=comparison["receipt"],after=comparison[base["identity"]],rows=len(rows))
    return dict(base,sample=summary,evidence=digest([base["evidence"],contract,rows,summary]))


def request_view(data):
    if type(data) is not dict or "spec" not in data or not set(data)<={"spec","choice","rows","contract"}:
        return dict(status="HOLD",effects=[])
    if "rows" in data or "contract" in data:
        return sample_preview(data["spec"],data.get("rows"),data.get("contract"),data.get("choice"))
    return preview(data["spec"],data.get("choice"))


def cli():
    raw = sys.stdin.buffer.read(65537)
    fail = dict(status="HOLD",effects=[])
    try:
        data = parse(raw) if len(raw)<=65536 else None
        result = request_view(data)
    except (ValueError,UnicodeError,RecursionError):
        result = fail
    print(json.dumps(result,sort_keys=True))
    return 0 if result["status"] in ("REVIEW","NO_CHANGE") else 3


if __name__=="__main__":
    raise SystemExit(cli())

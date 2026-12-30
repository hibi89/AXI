"""Check evidence about semantic columns separately from static program shape."""
from copy import deepcopy
import json
from axz_p15 import fixed
from axi_review import preview, digest, validate_case, apply, compile_plan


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


def sample():
    return [dict(업체="가",증빙="x",금액=100),dict(업체="나",증빙="x",금액=100)]


def trials():
    spec = fixed()
    rows = sample()
    verified = contract_for(spec)
    yield "clean",rows,verified,"REVIEW"
    yield "extras",[dict(r,비고="private-marker") for r in rows],verified,"REVIEW"
    yield "reversed",rows[::-1],verified,"REVIEW"
    yield "empty",[],verified,"HOLD"
    yield "missing",rows,None,"CHOOSE"
    for k in rows[0]:
        yield "absent-"+k,[rows[0],{a:b for a,b in rows[1].items() if a!=k}],verified,"HOLD"
    for k,v in (("업체",""),("업체","UNKNOWN"),("업체","가 "),("금액",True),
                ("금액",1.1),("금액",10**12+1),("증빙",None),("증빙","\n")):
        yield "value-"+k,[rows[0],dict(rows[1],**{k:v})],verified,"HOLD"
    for k,v in (("roles",dict(verified["roles"],vendor="buyer")),("unit","dollars"),
                ("project","C"),("revision",True),("revision",2),
                ("mapping",dict(spec["fields"],vendor="거래처"))):
        yield k,rows,dict(verified,**{k:v}),"HOLD"


def run():
    spec = fixed()
    outcomes = []
    for name,rows,contract,expected in trials():
        backup = deepcopy([spec,rows,contract])
        result = sample_preview(spec,rows,contract)
        assert result["status"]==expected and result["effects"]==[]
        assert backup==[spec,rows,contract]
        assert "private-marker" not in json.dumps(result)
        if expected=="REVIEW":
            assert result["sample"]["before"]["total_cents"]==100
            assert result["sample"]["after"]["total_cents"]==200
        else:
            assert "candidate" not in result
        outcomes.append([name,expected,preview(spec)["status"]])
    print("LAB_RESULT "+json.dumps(dict(method="sample_check",tested=len(outcomes),missed=0,
          static_only=sum(x[1]!=x[2] for x in outcomes),cases=outcomes),sort_keys=True))

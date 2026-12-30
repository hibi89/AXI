"""Match complete reviewed AST families with consistent local-name bindings."""
import ast
from difflib import unified_diff
import json
from axz_p12 import BASE, propose
from axi.task import digest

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


def run():
    fields = dict(receipt="ref",vendor="shop",cents="minor")
    for name,fn in [("original",propose),("families",propose_family)]:
        valid,rejected,unsafe = 0,0,0
        for family,program in FORMS.items():
            for source in (program,program.replace("reference","청구").replace("seen","내역"),
                           program.replace("item","invoice").replace("\n","\r\n")):
                result = fn(source,fields)
                if result["decision"]=="DRAFT":
                    assert not result["allowed_effects"] and identify(result["source"],fields,True)[0]==family
                    valid += 1
                elif name=="families":
                    raise AssertionError(family)
                for old,new in [('!=','=='),('len(','sum('),('"HOLD"','"OK"'),
                                ('"minor"','"tax"'),(' = {}',' = []'),('sum(','len(')]:
                    changed = source.replace(old,new)
                    assert changed!=source
                    if fn(changed,fields)["decision"]!="HOLD":
                        unsafe += 1
                    rejected += 1
        print("LAB_RESULT "+json.dumps(dict(method=name,tested=9+rejected,missed=unsafe,
             accepted=valid,invalid=rejected),sort_keys=True))

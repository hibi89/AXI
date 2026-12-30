"""Review-only structural transfer for small standalone settlement functions."""
import ast
from difflib import unified_diff
import keyword
from axi.task import digest

BASE = """def reconcile(items):
    seen = {}
    for item in items:
        reference = item["ref"]
        if reference in seen and seen[reference] != item["minor"]:
            return ["HOLD", None, None]
        seen[reference] = item["minor"]
    return ["OK", sum(seen.values()), len(seen)]
"""


def inspect_shape(source, fields, paired=False):
    if type(source) is not str or len(source.encode())>8192 or "\x00" in source:
        return None
    if type(fields) is not dict or set(fields)!={"vendor","receipt","cents"}:
        return None
    if any(type(s) is not str or not s or len(s)>64 or not s.isprintable()
           for s in fields.values()) or len(set(fields.values()))!=3:
        return None
    try:
        tree = ast.parse(source)
    except (ValueError,SyntaxError,RecursionError):
        return None
    match tree.body:
        case [ast.FunctionDef(name=fn,args=ast.arguments(args=[ast.arg(arg=arg)]),
                body=[ast.Assign(targets=[ast.Name(id=table)]),
                      ast.For(target=ast.Name(id=row),body=[
                      ast.Assign(targets=[ast.Name(id=key)],value=rhs),_,_]),_])]:
            pass
        case _:
            return None
    names = [fn,arg,table,row,key]
    if len(set(names))!=5 or set(names)&{"len","sum"} or any(keyword.iskeyword(s) for s in names):
        return None
    expected = ast.parse(BASE)
    func = expected.body[0]
    func.name = fn
    func.args.args[0].arg = arg
    bindings = dict(items=arg,seen=table,item=row,reference=key)
    for n in ast.walk(expected):
        if isinstance(n,ast.Name):
            n.id = bindings.get(n.id,n.id)
        if isinstance(n,ast.Subscript) and isinstance(n.slice,ast.Constant):
            n.slice.value = fields["receipt" if n.slice.value=="ref" else "cents"]
    assignment = func.body[1].body[0]
    if paired:
        vendor = ast.Subscript(value=ast.Name(id=row,ctx=ast.Load()),
                               slice=ast.Constant(fields["vendor"]),ctx=ast.Load())
        assignment.value = ast.Tuple(elts=[vendor,assignment.value],ctx=ast.Load())
    if ast.dump(tree)!=ast.dump(expected) or rhs.lineno!=rhs.end_lineno:
        return None
    return row,rhs


def propose(source,fields):
    info = inspect_shape(source,fields)
    if info is None:
        return dict(decision="HOLD")
    row,rhs = info
    # Python AST columns are byte offsets in UTF-8, not character indices.
    raw = source.encode()
    start = sum(map(len,raw.splitlines(keepends=True)[:rhs.lineno-1]))
    lo,hi = start+rhs.col_offset,start+rhs.end_col_offset
    replacement = ("("+row+"["+repr(fields["vendor"])+"], ").encode()+raw[lo:hi]+b")"
    revised = (raw[:lo]+replacement+raw[hi:]).decode()
    if not inspect_shape(revised,fields,True):
        return dict(decision="HOLD")
    return dict(decision="DRAFT",review=digest([fields,source,revised]),source=revised,
                patch="".join(unified_diff(source.splitlines(True),revised.splitlines(True))),
                allowed_effects=[])


def run():
    import json
    fields = dict(vendor="shop",receipt="ref",cents="minor")
    korean = BASE.replace("reconcile","합산").replace("reference","전표").replace("item","항목")
    rename = BASE.replace("items","records").replace("item","bill").replace("seen","ledger")
    cases = [(BASE,fields),(korean,fields),(rename,fields),
             (BASE.replace("minor","금액").replace("ref\"","번호\""),
              dict(vendor="회사",receipt="번호",cents="금액")),
             (BASE.replace("\n","\r\n"),fields),
             ("# sample\n"+rename.replace('"',"'"),fields)]
    negative = [(BASE.replace("!=","=="),fields),(BASE.replace("len(seen)","0"),fields),
        (BASE.replace("reference =","seen ="),fields),(BASE+BASE,fields),
        (BASE.replace("for item","for seen"),fields),(BASE.replace("seen","sum"),fields),
        (BASE,dict(fields,vendor="ref")),(BASE,dict(fields,cents="amount")),
        ("@unknown\n"+BASE,fields),(BASE.replace("return [\"HOLD\"","return [\"OK\""),fields),
        ("# broken\n(",fields),(BASE.replace("reconcile","len"),fields)]
    drafts = []
    for source,mapping in cases:
        answer = propose(source,mapping)
        assert answer["decision"]=="DRAFT" and not answer["allowed_effects"]
        assert propose(answer["source"],mapping)["decision"]=="HOLD"
        drafts.append(answer["review"])
    for source,mapping in negative:
        assert propose(source,mapping)["decision"]=="HOLD"
    print("LAB_RESULT "+json.dumps(dict(method="shape",tested=len(cases)+len(negative),
          missed=0,valid=len(cases),rejected=len(negative),reviews=drafts),sort_keys=True))

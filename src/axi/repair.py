"""Offline, review-only edits for two built-in programs. Never executes caller text."""
import ast
from difflib import unified_diff
import hashlib
from .backend import apply, compile_plan
from .task import digest, require

CSV_PROGRAM = '''import csv, json
from pathlib import Path

def settle(path):
    amounts = {}
    with path.open(encoding="utf8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["receipt"]
            amount = int(row["cents"])
            if amounts.setdefault(key, amount) != amount:
                return ["HOLD", None, None]
    return ["OK", sum(amounts.values()), len(amounts)]

if __name__ == "__main__":
    try:
        print(json.dumps(settle(Path("input.csv"))))
    except (ValueError, KeyError):
        print(json.dumps(["INVALID", None, None]))
'''
JSON_PROGRAM = '''import json
from pathlib import Path

def reconcile(items):
    seen = {}
    for item in items:
        reference = item["ref"]
        if reference in seen and seen[reference] != item["minor"]:
            return ["HOLD", None, None]
        seen[reference] = item["minor"]
    return ["OK", sum(seen.values()), len(seen)]

if __name__ == "__main__":
    print(json.dumps(reconcile(json.loads(Path("imports/invoices.json").read_bytes()))))
'''
PROJECTS = {
    "A": ("settle.py", CSV_PROGRAM, "key", "receipt", "vendor"),
    "B": ("lib/reconcile.py", JSON_PROGRAM, "reference", "ref", "shop"),
}
REQUESTS = {
    "거래처마다 전표 번호를 따로 세 줘": "vendor_receipt",
    "거래처와 전표 번호가 모두 같을 때만 중복으로 처리해 줘": "vendor_receipt",
    "회사 전체에서 전표 번호만으로 중복을 빼 줘": "receipt",
}


def checksum(source):
    return hashlib.sha256(source.encode("utf8")).hexdigest()


def compare_keys():
    rows = [dict(vendor=v, receipt=r, cents=n) for v, r, n in
            [("x","A",100), ("x","A",100), ("x","B",50), ("y","A",100)]]
    variants = {}
    for key in ("receipt", "vendor_receipt"):
        case = dict(identity=key, rows=rows, conflict="hold")
        variants[key] = apply(case, compile_plan(case))
    return variants


def edit_expression(source, target, receipt, vendor):
    """Only rewrite a single simple assignment in the built-in ASCII fixtures."""
    require(source.isascii(), "unsupported source")
    matches = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Assign)
               and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
               and n.targets[0].id == target]
    require(len(matches) == 1, "ambiguous key assignment")
    rhs = matches[0].value
    require(isinstance(rhs, ast.Subscript) and isinstance(rhs.value, ast.Name)
            and isinstance(rhs.slice, ast.Constant) and rhs.slice.value == receipt
            and rhs.lineno == rhs.end_lineno, "unsupported key")
    start = sum(map(len, source.splitlines(keepends=True)[:rhs.lineno-1])) + rhs.col_offset
    old = ast.get_source_segment(source, rhs)
    new = f'({rhs.value.id}["{vendor}"], {old})'
    revised = source[:start] + new + source[start+len(old):]
    ast.parse(revised)
    return revised


def draft(project, request):
    require(project in PROJECTS and type(request) is str and len(request) <= 512, "fixture")
    path, source, target, receipt, vendor = PROJECTS[project]
    text = " ".join(request.strip().rstrip(".").split())
    identity = REQUESTS.get(text)
    result = dict(schema="axi.repair.v1", project=project, identity=identity,
                  execution="NOT_RUN", model_calls=0, allowed_effects=[], changes=[],
                  scope="builtin_synthetic", comparison=compare_keys(),
                  constraints=dict(amount="cents", conflict="hold", output="review_only"))
    if text == "중복을 빼 줘":
        return dict(result, decision="CHOOSE", reason="identity_required",
                    question="전표 번호가 회사 전체에서 유일한가요, 거래처 안에서만 유일한가요?")
    if not identity:
        return dict(result, decision="HOLD", reason="unsupported_request")
    if identity == "receipt":
        return dict(result, decision="NO_CHANGE", reason="already_receipt")
    new = edit_expression(source, target, receipt, vendor)
    edits = [(path, source, new)]
    if project == "A":
        edits.append(("policy.txt", "receipt\n", identity+"\n"))
    for name, before, after in edits:
        result["changes"].append(dict(file=name, requirement="P04",
            before=checksum(before), after=checksum(after),
            patch="".join(unified_diff(before.splitlines(True), after.splitlines(True),
                                       "a/"+name, "b/"+name))))
    return dict(result, decision="DRAFT", review_digest=digest(result))

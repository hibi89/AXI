"""Narrow offline domain tools. Inputs are synthetic data, never runnable scripts."""
import ast
import html
from datetime import date
from urllib.parse import urlsplit

from .task import fields, label, require

DOMAINS = ("frontend.table", "research.evidence", "qa.python", "workflow.events")


def table(data):
    fields(data, "heading columns rows")
    columns = data["columns"]
    label(data["heading"])
    require(type(columns) is list and 1 <= len(columns) <= 12, "columns")
    for col in columns:
        label(col)
    require(len(set(columns)) == len(columns), "duplicate keys")
    require(type(data["rows"]) is list and len(data["rows"]) <= 200, "row count")
    def escaped(value):
        require("\x00" not in value, "NUL in table")
        value.encode("utf-8")
        return html.escape(value)
    title = escaped(data["heading"])
    cells = "".join('<th scope="col">' + escaped(c) + "</th>" for c in columns)
    rows = []
    for row in data["rows"]:
        require(type(row) is dict and set(row) == set(columns)
                and all(type(v) in (str, int) for v in row.values()), "row schema")
        rows.append("<tr>" + "".join("<td>" + escaped(str(row[c])) + "</td>"
                                     for c in columns) + "</tr>")
    document = ('<!doctype html><html lang="ko"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
                '<title>' + title + '</title><style>body{font:1rem system-ui;color:#172735;margin:5vw}'
                'section{overflow:auto}table{border-collapse:collapse;width:100%}'
                'th,td{text-align:left;padding:.8rem;border-bottom:1px solid #cad6da}'
                'th{background:#132f45;color:white}caption{text-align:left;font-size:1.5rem;'
                'font-weight:650;padding:1rem 0}</style><body><main><section aria-label="' + title +
                '" tabindex="0"><table><caption>' + title + '</caption><thead><tr>' + cells +
                '</tr></thead><tbody>' + "".join(rows) + '</tbody></table></section></main></body></html>')
    return {"html": document, "rows": len(rows)}


def source_identity(url):
    """Identify a document without fetching it. Preserve path and query semantics."""
    require(not any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url)
            and "\\" not in url, "invalid URL characters")
    uri = urlsplit(url)
    require(uri.scheme == "https" and uri.hostname and uri.username is None
            and uri.password is None and not uri.netloc.endswith(":"), "invalid source")
    port = uri.port
    require(port != 0, "invalid port")
    host = uri.hostname.removesuffix(".")
    require(host and not host.endswith("."), "invalid host")
    return (host, 443 if port is None else port, uri.path or "/", uri.query)


def _validate_source(item, today, seen):
    for val in item.values():
        label(val)
    identity = source_identity(item["url"])
    require(identity not in seen, "duplicate document")
    seen.add(identity)
    published, checked, expires = [date.fromisoformat(item[k]) for k in ("published", "checked", "expires")]
    require(published <= checked <= today and checked <= expires, "source dates")
    return expires


def evidence(data):
    fields(data, "as_of sources")
    label(data["as_of"])
    today = date.fromisoformat(data["as_of"])
    require(type(data["sources"]) is list and data["sources"], "no sources")
    claims = {}
    expired = []
    seen = set()
    for item in data["sources"]:
        fields(item, "url published checked expires subject value")
        expires = _validate_source(item, today, seen)
        if expires < today:
            expired.append(item["url"])
        else:
            claims.setdefault(item["subject"], {}).setdefault(item["value"], []).append(item)
    disputes = sorted(k for k, values in claims.items() if len(values) > 1)
    return {"status": "HOLD" if disputes or expired or not claims else "OK",
            "claims": claims, "expired": expired, "disputed": disputes, "online_verified": False}


def scoped_evidence(data):
    """Evaluate a local proposal. No retrieval, execution or promotion."""
    from .task import digest
    keys = ("subject", "target_version", "environment")
    fields(data, "as_of subject target_version environment current sources")
    for key in (*keys, "as_of", "current"):
        label(data[key])
    today = date.fromisoformat(data["as_of"])
    require(type(data["sources"]) is list, "sources")
    seen, applicable, excluded, expired = set(), [], [], []
    for item in data["sources"]:
        fields(item, "url published checked expires subject value source_version target_version environment")
        # Exclusion is not a way to bypass validation of a supplied document.
        until = _validate_source(item, today, seen)
        mismatches = [k for k in keys if item[k] != data[k]]
        if mismatches:
            excluded.append(dict(source=item, reasons=mismatches))
        elif until < today:
            expired.append(item)
        else:
            applicable.append(item)
    applicable.sort(key=lambda item: item["url"])
    expired.sort(key=lambda item: item["url"])
    excluded.sort(key=lambda row: row["source"]["url"])
    values = {item["value"] for item in applicable}
    reasons = []
    if not applicable and not expired:
        reasons.append("no_applicable_source")
    if expired:
        reasons.append("expired_source")
    if len(values) > 1:
        reasons.append("conflicting_values")
    result = dict(as_of=data["as_of"], target={k: data[k] for k in keys},
                  current=data["current"], input_digest=digest(data),
                  applicable=applicable, expired=expired, excluded=excluded,
                  online_verified=False, reasons=reasons)
    if reasons:
        return dict(result, status="HOLD")
    value, = values
    return dict(result, status="OK", recommendation="KEEP" if value == data["current"]
                else "REVIEW_CHANGE", value=value)


def mutable_literal(expr):
    """Only report containers known to be retained, without evaluating user code."""
    if isinstance(expr, (ast.List, ast.Set, ast.Dict, ast.ListComp, ast.SetComp, ast.DictComp)):
        return True
    if isinstance(expr, ast.Tuple):
        return any(mutable_literal(element) for element in expr.elts)
    if isinstance(expr, ast.IfExp):
        return mutable_literal(expr.body) and mutable_literal(expr.orelse)
    return False


def _literal(node):
    if isinstance(node, ast.Constant):
        return node.value
    if (isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub))
            and isinstance(node.operand, ast.Constant) and type(node.operand.value) in (int, float, complex)):
        return -node.operand.value if isinstance(node.op, ast.USub) else node.operand.value
    return _DYNAMIC


_DYNAMIC = object()


def _additional(node):
    if isinstance(node, ast.Assert) and isinstance(node.test, ast.Tuple):
        if any(not isinstance(e, ast.Starred) for e in node.test.elts):
            yield "assert-tuple", node.lineno
    elif isinstance(node, ast.Dict):
        seen = set()
        for key in node.keys:
            value = _literal(key)
            if value is _DYNAMIC:
                continue
            if value in seen:
                yield "duplicate-key", key.lineno
            seen.add(value)
    elif isinstance(node, ast.Compare):
        left = node.left
        for op, right in zip(node.ops, node.comparators):
            if isinstance(op, (ast.Is, ast.IsNot)) and any(
                    type(_literal(side)) in (str, bytes, int, float, complex) for side in (left, right)):
                yield "identity-literal", left.lineno
            left = right


def review(data, *, extended=False):
    fields(data, "source")
    source = data["source"]
    label(source)
    require(len(source) <= 12000, "source limit")
    tree = ast.parse(source)
    findings = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append({"line": node.lineno, "rule": "bare-except"})
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for value in node.args.defaults + node.args.kw_defaults:
                if mutable_literal(value):
                    findings.append({"line": value.lineno, "rule": "mutable-default"})
        if extended:
            findings.extend(dict(line=line, rule=rule) for rule, line in _additional(node))
    rules = ["bare-except", "mutable-default"]
    if extended:
        rules.extend(["assert-tuple", "duplicate-key", "identity-literal"])
        findings.sort(key=lambda item: item["line"])
    return {"findings": findings, "executed": False, "rules": rules}


def submit_review(path):
    from .node import bounded
    from .storage import submit
    source = bounded(path, 48003).decode("utf-8-sig")
    label(source)
    require(len(source) <= 12000, "source limit")
    version = "qa.python.v2"
    return submit(dict(task_id="review", family="qa.python", objective=version,
                       requirements=[dict(id="R1", text=version, weight=100, critical=True,
                                          acceptance_ref=version)], input_refs=[],
                       constraints=dict(offline=True, budget=2, allowed_paths=["out/result.json"]),
                       output_schema=dict(path="out/result.json", type="object"),
                       environment_fingerprint="cpu", risk_class="synthetic", evaluator_version=version,
                       approved_capabilities=["scratch-write"], case=dict(source=source)))


def workflow(data):
    fields(data, "events")
    require(type(data["events"]) is list, "events")
    seen = {}
    states = {}
    transitions = {None: ["open"], "open": ["approved", "cancelled"], "approved": ["done"]}
    for event in data["events"]:
        fields(event, "id order state")
        for val in event.values():
            label(val)
        key = event["id"]
        if key in seen:
            require(event == seen[key], "event conflict")
            continue
        order = event["order"]
        require(event["state"] in transitions.get(states.get(order), []), "transition")
        states[order] = event["state"]
        seen[key] = event
    return {"states": states, "applied": len(seen), "duplicates": len(data["events"]) - len(seen)}


def solve_domain(task):
    family = task["family"]
    extended = family == "qa.python" and task["evaluator_version"] == "qa.python.v2"
    scoped = family == "research.evidence" and task["evaluator_version"] == "research.evidence.v2"
    version = family + (".v2" if extended or scoped else ".v1")
    require(not task["input_refs"] and task["objective"] == task["evaluator_version"] == version
            and task["requirements"] == [dict(id="R1", text=version, weight=100, critical=True,
                                              acceptance_ref=version)], "unsupported contract")
    result = (scoped_evidence(task["case"]) if scoped else
              review(task["case"], extended=True) if extended else
              dict(zip(DOMAINS, (table, evidence, review, workflow)))[family](task["case"]))
    return result, {"route": "L1", "tool": version, "model_calls": 0,
                    "decision": result.get("status", "OK")}

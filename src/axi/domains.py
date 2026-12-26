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


def _flow(tree):
    """Only direct siblings and lexical exits. Do not infer branch conditions."""
    jumps = (ast.Return, ast.Raise, ast.Break, ast.Continue)
    loops = (ast.For, ast.AsyncFor, ast.While)
    scopes = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)
    pending = [(tree, False, 0)]
    while pending:
        node, final, depth = pending.pop()
        if final and (isinstance(node, ast.Return) or
                      (isinstance(node, (ast.Break, ast.Continue)) and not depth)):
            yield dict(line=node.lineno, rule="finally-exit")
        if isinstance(node, scopes):
            final, depth = False, 0
        for field, value in ast.iter_fields(node):
            if isinstance(value, ast.AST):
                pending.append((value, final, depth))
                continue
            if not isinstance(value, list):
                continue
            entering = field == "finalbody"
            inside = 0 if entering else depth + int(field == "body" and isinstance(node, loops))
            for index, child in enumerate(value):
                if not isinstance(child, ast.AST):
                    continue
                if (index and isinstance(child, ast.stmt)
                        and isinstance(value[index-1], jumps)):
                    yield dict(line=child.lineno, rule="unreachable-next")
                pending.append((child, final or entering, inside))


def review(data, *, extended=False, flow=False):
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
    if flow:
        require(extended, "flow needs v2 rules")
        findings.extend(_flow(tree))
    if extended:
        rules.extend(["assert-tuple", "duplicate-key", "identity-literal"])
        if flow:
            rules.extend(["unreachable-next", "finally-exit"])
        findings.sort(key=lambda item: item["line"])
    return {"findings": findings, "executed": False, "rules": rules}


def submit_review(path, *, flow=False):
    from .node import bounded
    from .storage import submit
    source = bounded(path, 48003).decode("utf-8-sig")
    label(source)
    require(len(source) <= 12000, "source limit")
    version = "qa.python.v3" if flow else "qa.python.v2"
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
    flow = family == "qa.python" and task["evaluator_version"] == "qa.python.v3"
    extended = flow or (family == "qa.python" and task["evaluator_version"] == "qa.python.v2")
    scoped = family == "research.evidence" and task["evaluator_version"] == "research.evidence.v2"
    version = family + (".v3" if flow else ".v2" if extended or scoped else ".v1")
    require(not task["input_refs"] and task["objective"] == task["evaluator_version"] == version
            and task["requirements"] == [dict(id="R1", text=version, weight=100, critical=True,
                                              acceptance_ref=version)], "unsupported contract")
    result = (scoped_evidence(task["case"]) if scoped else
              review(task["case"], extended=True, flow=flow) if extended else
              dict(zip(DOMAINS, (table, evidence, review, workflow)))[family](task["case"]))
    return result, {"route": "L1", "tool": version, "model_calls": 0,
                    "decision": result.get("status", "OK")}


def research_review(run):
    """Replay a v2 decision from the submitted task without fetching source URLs."""
    return _research_reviews(run)[0]


def _research_reviews(*runs):
    """Use one consistent ledger snapshot for both sides of a comparison."""
    from pathlib import Path
    import re
    from .storage import ledger

    for run in runs:
        require(type(run) is str and re.fullmatch("[0-9a-f]{32}", run), "run id")
    root = Path(".axi")
    require((root/"store.sqlite").is_file(), "workspace required")
    with ledger() as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        return [_replay_research(db, root, run) for run in runs]


def _replay_research(db, root, run):
    from pathlib import Path
    import stat
    from .storage import checked_spec, matches
    from .task import canonical, digest, parse

    task, checksum = checked_spec(db, run)
    require(task["family"] == "research.evidence" and task["evaluator_version"] == "research.evidence.v2"
            and task["approved_capabilities"] == ["scratch-write"], "research v2 required")
    rows = db.execute("SELECT state,detail FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 4",
                      (run,)).fetchall()
    require(len(rows) == 4 and [s for s,_ in rows[1:]] == ["EVALUATING","RUNNING","PRECHECK"],
            "no finished research result")
    result, expected = solve_domain(task)
    status = "HOLD" if result["status"] == "HOLD" else "COMPLETED"
    final, metrics, running, precheck = [parse(raw) for _,raw in rows]
    require(rows[0][0] == status and type(final) is dict and type(metrics) is dict
            and running == {"package": None} and precheck == {"policy":"synthetic-v1"},
            "research state mismatch")
    elapsed = metrics.pop("solve_ns", None)
    auto = dict(expected, selection="auto.v1", selection_reason="local_rule")
    require(type(elapsed) is int and elapsed >= 0 and canonical(metrics) in
            (canonical(expected), canonical(auto)), "unexpected research route")
    sha = digest(result)
    path = task["output_schema"]["path"]
    require(final.get("artifact") == sha and final.get("path") == path, "result mismatch")
    raw = canonical(result).encode()
    for file in (root/"objects"/sha, root/"workspaces"/run/path):
        for parent in file.parents:
            if parent == Path("."):
                break
            info = parent.lstat()
            require(stat.S_ISDIR(info.st_mode) and not getattr(info,"st_file_attributes",0) & 1024,
                    "invalid research directory")
        require(matches(file, raw), "research file changed")
    return dict(run_id=run, state=status, task_digest=checksum, artifact=sha,
                summary=_review_text(result), result=result)


def _quoted(value):
    import json
    import unicodedata
    # Keep every operator-supplied field inside one quoted line.
    text = json.dumps(value, ensure_ascii=False)
    return "".join(ascii(c)[1:-1] if unicodedata.category(c) in
                   ("Cc","Cf","Cs","Zl","Zp") else c for c in text)


def _review_text(result):
    quoted = _quoted
    labels = {"subject":"주제", "target_version":"대상 버전", "environment":"환경",
              "no_applicable_source":"적용 가능한 자료 없음", "expired_source":"유효기간 만료",
              "conflicting_values":"자료 간 값 상충"}
    target = result["target"]
    if result["status"] == "HOLD":
        verdict = "판단 보류 · " + ", ".join(labels[r] for r in result["reasons"])
    elif result["recommendation"] == "KEEP":
        verdict = "현행 유지"
    else:
        verdict = "변경 검토 · 후보 값 " + quoted(result["value"])
    lines = [verdict, "기준일 " + quoted(result["as_of"]) + " · 온라인 최신성 미확인 · 자동 적용 없음",
             " · ".join(labels[k]+" "+quoted(target[k]) for k in ("subject","target_version","environment")),
             "현행 값 " + quoted(result["current"]), "자료별 근거"]

    def source(item, why):
        lines.extend([why + " · 자료 버전 " + quoted(item["source_version"]) + " · 값 " + quoted(item["value"]),
                      "  " + quoted(item["url"]),
                      "  " + " · ".join(labels[k]+" "+quoted(item[k]) for k in
                                       ("subject","target_version","environment")),
                      "  발행 " + quoted(item["published"]) + " · 확인 " + quoted(item["checked"])
                      + " · 만료 " + quoted(item["expires"])])

    for item in result["applicable"]:
        source(item, "조건 일치")
    for item in result["expired"]:
        source(item, "만료")
    for row in result["excluded"]:
        source(row["source"], "제외 · " + ", ".join(labels[r] for r in row["reasons"]) + " 불일치")
    if len(lines) == 5:
        lines.append("제공된 자료 없음")
    return "\n".join(lines)


def _research_index(result):
    docs = {}
    for group in ("applicable", "expired", "excluded"):
        for row in result[group]:
            item = row["source"] if group == "excluded" else row
            docs[source_identity(item["url"])] = (item, group)
    return docs


def compare_research(before, after):
    """Compare only two independently replayed decisions for the same question."""
    require(before != after, "select two different runs")
    left, right = _research_reviews(before, after)
    a, b = left["result"], right["result"]
    require(a["target"] == b["target"] and a["current"] == b["current"], "different research targets")
    start, end = (date.fromisoformat(r["as_of"]) for r in (a, b))
    require(start <= end, "research dates reversed")
    old, new = _research_index(a), _research_index(b)
    added = [new[k][0]["url"] for k in sorted(new.keys()-old.keys())]
    removed = [old[k][0]["url"] for k in sorted(old.keys()-new.keys())]
    edits, transitions = [], []
    for key in sorted(old.keys() & new.keys()):
        prev, was = old[key]
        curr, now = new[key]
        changed = sorted(k for k in prev if k != "url" and prev[k] != curr[k])
        if changed:
            edits.append(dict(url=curr["url"], fields=changed))
        if was != now:
            transitions.append(dict(url=curr["url"], before=was, after=now))

    def verdict(result):
        return (result.get("recommendation", "HOLD"), result.get("value"), result["reasons"])

    decision_changed = verdict(a) != verdict(b)
    summary = ["판정 변경" if decision_changed else "판정 동일",
               left["summary"].split("\n",1)[0] + " → " + right["summary"].split("\n",1)[0],
               "기준일 " + start.isoformat() + " → " + end.isoformat(),
               f"자료 추가 {len(added)}건 · 삭제 {len(removed)}건 · 수정 {len(edits)}건 · 적용 상태 변경 {len(transitions)}건"]
    fields_ko = {"published":"발행일", "checked":"확인일", "expires":"만료일", "source_version":"자료 버전",
                 "target_version":"대상 버전", "environment":"환경", "subject":"주제", "value":"값"}
    groups = {"applicable":"조건 일치", "expired":"만료", "excluded":"제외"}
    summary.extend("추가 · " + _quoted(url) for url in added)
    summary.extend("삭제 · " + _quoted(url) for url in removed)
    for row in edits:
        summary.append("수정 · " + _quoted(row["url"]) + " · " +
                       ", ".join(fields_ko[field] for field in row["fields"]))
    for row in transitions:
        summary.append("적용 상태 · " + _quoted(row["url"]) + " · " + groups[row["before"]] +
                       " → " + groups[row["after"]])
    for label, review in (("이전", left), ("이후", right)):
        summary.extend(["", label + " 실행 " + review["run_id"], review["summary"]])
    return dict(before=left, after=right, decision_changed=decision_changed, date_changed=start != end,
                added=added, removed=removed, edited=edits, transitions=transitions, summary="\n".join(summary))

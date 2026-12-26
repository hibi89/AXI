"""Redacted receipt exports. Inspection does not run anything or grant trust."""
from datetime import date
from pathlib import Path
import uuid

from .assets import today
import sqlite3
from .node import bounded
from .storage import ledger, publish, safe_dir, report
from .task import canonical, digest, fields, parse, require, validate

FORMAT = "axi-receipt-v1"


def export_run(run, include_result=False):
    events = report(run)["events"]
    last = events[-1]
    require(last["state"] in ("COMPLETED", "HOLD", "FAILED", "CANCELLED"), "unfinished")
    with ledger() as db:
        raw, expected = db.execute("SELECT spec,hash FROM tasks WHERE id=?", (run,)).fetchone()
    task = validate(parse(raw))
    require(expected == digest(task) == events[0]["detail"]["task_digest"], "contract digest")
    metrics = next((e["detail"] for e in reversed(events) if e["state"] == "EVALUATING"), {})
    key = last["detail"].get("artifact")
    artifact = None
    if include_result:
        require(key and len(key) == 64 and all(x in "0123456789abcdef" for x in key), "missing output")
        objects = safe_dir(Path(".axi/objects"))
        artifact = parse(bounded(objects / key, 1048576))
        require(digest(artifact) == key, "artifact integrity")
    dependencies = []
    if "asset_lock" in metrics:
        asset = metrics["asset_lock"]
        dependencies.append(dict(kind="asset", id=asset["asset_id"], version=asset["version"],
                                 sha256=asset["metadata_sha256"]))
    if metrics.get("route") == "PIPELINE":
        dependencies.extend(pipeline_refs(task))
    if metrics.get("route") in ("AXNODE", "L2", "L0"):
        ref = metrics.get("lock", metrics)
        dependencies.append(dict(kind="node", id=ref["node"], version=ref["version"],
                                 sha256=ref.get("source_sha256", ref.get("digest"))))
    usage = metrics.get("usage", last["detail"].get("usage", []))
    # Never copy raw inputs, free-text objectives, programs, paths or provider responses.
    data = dict(format=FORMAT, run_id=run, task_digest=expected, status=last["state"],
                events=[dict(state=e["state"], utc=e["utc"]) for e in events],
                dependencies=dependencies, artifact_sha256=key, result=artifact,
                metrics=dict(route=metrics.get("route"), elapsed_ns=metrics.get("elapsed_ns", metrics.get("solve_ns")),
                             selection_reason=metrics.get("selection_reason"),
                             calls=metrics.get("model_calls", last["detail"].get("model_calls", len(usage) if usage else None)),
                             tokens=[{k: call.get(k) for k in ("eval_tokens", "prompt_tokens")}
                                     for call in usage],
                             steps=len(metrics.get("steps", []))))
    folder = safe_dir(Path(".axi/exports"))
    filename = uuid.uuid4().hex + ".json"
    publish(folder, filename, canonical({"receipt": data, "sha256": digest(data)}).encode())
    return {"file": str(folder / filename), "sha256": digest(data), "result_included": include_result}


def pipeline_refs(task):
    from .graph import pipeline_order
    steps = task["case"]["steps"]
    return [dict(kind="node", id=steps[k]["node"], version=steps[k]["version"],
                 sha256=steps[k]["sha256"]) for k in pipeline_order(task)]


def local_version(ref, exact_spec=None):
    asset = ref["kind"] == "asset"
    root = Path(".axi")
    path = root / "store.sqlite"
    for item in (root, path, root / "store.sqlite-wal", root / "store.sqlite-shm"):
        if item.is_symlink() or (item.exists() and getattr(item.lstat(), "st_file_attributes", 0) & 1024):
            raise ValueError("unsafe local store")
    if not path.is_file():
        return None
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        from .storage import check_workspace
        check_workspace(db)
        table = "assets" if asset else "versions"
        if not db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
            return None
        args = (ref["id"], ref["version"])
        if asset:
            row = db.execute("SELECT metadata,hash,at FROM assets LEFT JOIN withdrawn USING(asset,version) "
                             "WHERE asset=? AND version=?", args).fetchone()
        else:
            row = db.execute("SELECT body,hash,(SELECT action FROM changes WHERE node=v.node AND "
                             "version=v.version ORDER BY seq DESC LIMIT 1) FROM versions v "
                             "WHERE node=? AND version=?", args).fetchone()
        if not row:
            return None
        body = parse(row[0])
        require(digest(body) == row[1], "local version damaged")
        if asset:
            payload = db.execute("SELECT data FROM payloads WHERE hash=?", (body["payload_sha256"],)).fetchone()
            require(payload and digest(parse(payload[0])) == body["payload_sha256"], "local data damaged")
            return dict(body, sha256=row[1], revoked_at=row[2])
        active = db.execute("SELECT version FROM active WHERE node=?", (ref["id"],)).fetchone()
        info = dict(body, sha256=row[1], status=row[2] if active == (ref["version"],) else "inactive")
        if exact_spec is not None and info["status"] == "promoted" and body["family"] == "backend.transform":
            from .transform import confirmed, activation
            hit = confirmed(db, exact_spec, body, activation(db, body))
            info["confirmed_result"] = hit[1]["artifact"] if hit else None
        return info
    finally:
        db.close()


def inspect_export(path, spec=None):
    envelope = parse(bounded(path, 1048576))
    fields(envelope, "receipt sha256")
    data = envelope["receipt"]
    fields(data, "format run_id task_digest status events dependencies artifact_sha256 result metrics")
    require(digest(data) == envelope["sha256"] and data["format"] == FORMAT, "receipt digest")
    require(type(data["dependencies"]) is list and len(data["dependencies"]) <= 32, "dependencies")
    if data["result"] is not None:
        require(digest(data["result"]) == data["artifact_sha256"], "result digest")
    require(type(data["metrics"]) is dict, "metrics")
    issues = []
    if spec is not None:
        validate(spec)
        if digest(spec) != data["task_digest"]:
            issues.append({"issue": "different_task"})
    else:
        issues.append({"issue": "task_not_supplied"})
    if data["status"] != "COMPLETED":
        issues.append({"issue": "original_not_completed"})
    if data["metrics"].get("route") == "L3":
        issues.append({"issue": "model_required"})
    if spec and spec["family"] == "backend.transform" and data["metrics"].get("route") == "L1":
        issues.append({"issue": "operator_program_required"})
    if spec and spec["family"] == "backend.pipeline":
        if data["metrics"].get("route") != "PIPELINE" or data["dependencies"] != pipeline_refs(spec):
            issues.append({"issue": "pipeline_references_changed"})
    exact = data["metrics"].get("route") == "L0"
    if exact and len(data["dependencies"]) != 1:
        issues.append({"issue": "missing_exact_reference"})
    for ref in data["dependencies"]:
        fields(ref, "kind id version sha256")
        require(ref["kind"] in ("asset", "node") and type(ref["id"]) is str
                and type(ref["version"]) is int, "reference")
        asset = ref["kind"] == "asset"
        found = local_version(ref, spec if exact and not issues else None)
        reason = None
        if not found:
            reason = "missing"
        elif found["sha256"] != ref["sha256"]:
            reason = "different_version_digest"
        elif asset and (found["revoked_at"] or today() > date.fromisoformat(found["review_at"])):
            reason = "asset_unavailable"
        elif not asset and found["status"] != "promoted":
            reason = "no_approval"
        elif exact and (not found.get("confirmed_result") or found["confirmed_result"] != data["artifact_sha256"]):
            reason = "confirmation_required"
        if reason:
            issues.append(dict(reference=ref, issue=reason))
    return dict(status="HOLD" if issues else "REFERENCES_MATCH", trust="UNASSESSED",
                issues=issues, sha256=envelope["sha256"], result_included=data["result"] is not None,
                artifact_sha256=data["artifact_sha256"])


def export_table(run):
    """Only export an exact match to our current static renderer. Never launch a browser."""
    import hashlib
    from .domains import solve_domain
    events = report(run)["events"]
    require(events[-1]["state"] == "COMPLETED", "table not completed")
    with ledger() as db:
        raw, expected = db.execute("SELECT spec,hash FROM tasks WHERE id=?", (run,)).fetchone()
    spec = validate(parse(raw))
    allowed = (spec["family"] == "frontend.table" or
               (spec["family"] == "qa.python" and spec["evaluator_version"] in ("qa.python.v2","qa.python.v3")))
    require(allowed and digest(spec) == expected ==
            events[0]["detail"]["task_digest"], "table contract")
    result, _ = solve_domain(spec)
    key = digest(result)
    require(events[-1]["detail"].get("artifact") == key and
            bounded(Path(".axi/objects") / key, 1048576) == canonical(result).encode(),
            "table changed")
    if spec["family"] == "qa.python":
        from .domains import table
        guidance = {"bare-except": "처리할 예외 종류를 구체적으로 지정하세요.",
                    "mutable-default": "기본값을 None으로 두고 함수 안에서 새 객체를 만드세요.",
                    "assert-tuple": "조건식과 실패 메시지를 분리하세요.",
                    "duplicate-key": "같은 키의 앞선 값이 사라지는지 확인하세요.",
                    "unreachable-next": "같은 블록의 직전 문장이 제어를 넘깁니다. 순서와 들여쓰기를 확인하세요.",
                    "finally-exit": "finally를 빠져나가면서 기존 반환값이나 예외가 사라질 수 있습니다. 흐름을 확인하세요.",
                    "identity-literal": "값 비교가 목적이면 == 또는 != 를 사용하세요."}
        rows = [{"줄": issue["line"], "규칙": issue["rule"], "검토 사항": guidance[issue["rule"]]}
                for issue in result["findings"]]
        require(len(rows) <= 200, "review table limit")
        result = table(dict(heading=f'Python 정적 검토 · {len(result["rules"])}개 규칙 · {len(rows)}건 · 코드 실행 없음',
                            columns=["줄", "규칙", "검토 사항"], rows=rows))
    content = result["html"].encode("utf-8")
    folder = safe_dir(Path(".axi/exports"))
    filename = uuid.uuid4().hex + ".html"
    publish(folder, filename, content)
    return dict(file=str(folder / filename), sha256=hashlib.sha256(content).hexdigest(),
                rows=result["rows"])

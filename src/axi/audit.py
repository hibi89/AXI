"""Read-only consistency checks. No mutation, automatic promotion or network access."""
import sqlite3
from pathlib import Path
from datetime import date

from .assets import today, PATTERN
from .backend import KEYS
from .graph import graph, schedule
from .task import digest, parse
from .storage import _connection_boundary, matches, check_workspace, RestoreHold, receipt_matches
from .node import Container, bounded, MAX_SIZE, resolve


def link(path):
    return path.is_symlink() or (path.exists() and bool(getattr(path.lstat(), "st_file_attributes", 0) & 1024))


def inspect_store():
    return _inspect(audit)


def _inspect(reader):
    root = Path(".axi")
    path = root / "store.sqlite"
    with _connection_boundary:
        if link(root) or not path.is_file() or any(link(root / (path.name + suffix))
                                                  for suffix in ("", "-wal", "-shm", "-journal")):
            raise ValueError("missing local ledger")
        db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        try:
            check_workspace(db)
            return reader(db, root)
        except RestoreHold as exc:
            return {"status": "HOLD", "issues": [{"code": str(exc), "subject": "ledger"}]}
        except (TypeError, KeyError, RecursionError, ValueError, sqlite3.DatabaseError):
            return {"status": "HOLD", "issues": [{"code": "invalid_store", "subject": "ledger"}]}
    finally:
        with _connection_boundary:
            db.close()


def audit(db, root):
    issues = []
    def issue(code, subject):
        issues.append({"code": code, "subject": subject})
    tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {"tasks", "receipts"} <= tables:
        raise ValueError("ledger schema")
    for table, row, _, _ in db.execute("PRAGMA foreign_key_check"):
        issue("broken_reference", f"{table}/{row}")
    versions = {}
    states = {}
    if "versions" in tables:
        active = dict(db.execute("SELECT node,version FROM active"))
        for name, version, raw, checksum in db.execute("SELECT * FROM versions"):
            key = (name, version)
            subject = f"{name}@{version}"
            body = parse(raw)
            versions[key] = body
            if digest(body) != checksum or (body["node"], body["version"]) != key:
                issue("version_conflict", subject)
            if not db.execute("SELECT 1 FROM receipts WHERE id=? AND state='COMPLETED'",
                              (body["source_run"],)).fetchone():
                issue("broken_reference", subject)
            events = list(db.execute("SELECT action,evidence FROM changes WHERE node=? AND version=? "
                                     "ORDER BY seq", key))
            status = events[-1][0] if events else "unknown"
            states[key] = status
            if body["family"] == "backend.transform":
                evidence = [parse(x) for op, x in events if op == "validated"]
                if not any(item.get("checker") == "transform-exact.v1" and item.get("passed") == item.get("n")
                           and item.get("n", 0) >= 3 and item.get("version_digest") == digest(body)
                           for item in evidence):
                    issue("unverified", subject)
            elif not any(op == "validated" and parse(evidence).get("checks") == [True] * 5
                       and parse(evidence).get("checker") == "settlement-exact.v1"
                       for op, evidence in events):
                issue("unverified", subject)
            if (active.get(name) == version) != (status == "promoted"):
                issue("active_conflict", subject)
            if status in ("revoked", "quarantined") and active.get(name) == version:
                issue("revoked_dependency", subject)
            try:
                if body["family"] == "backend.transform":
                    from .expression import Program
                    Program(body["plan"]["expression"])
                else:
                    for identity in KEYS:
                        schedule(graph(body.get("strategy", "split.v1")), identity)
            except ValueError:
                issue("invalid_graph", subject)
    data = {}
    if "assets" in tables:
        for name, version, raw, checksum, revoked in db.execute(
                "SELECT asset,version,metadata,hash,at FROM assets LEFT JOIN withdrawn USING(asset,version)"):
            meta = parse(raw)
            subject = f"asset:{name}@{version}"
            data[(name, version)] = (checksum, revoked)
            if meta["asset_id"] != name or meta["version"] != version or digest(meta) != checksum:
                issue("version_conflict", subject)
            if today() > date.fromisoformat(meta["review_at"]):
                issue("expired", subject)
            row = db.execute("SELECT data FROM payloads WHERE hash=?", (meta["payload_sha256"],)).fetchone()
            if not row:
                issue("broken_reference", subject)
            elif digest(parse(row[0])) != meta["payload_sha256"]:
                issue("payload_corrupt", subject)
    tasks = 0
    for run, raw, checksum in db.execute("SELECT id,spec,hash FROM tasks"):
        tasks += 1
        spec = parse(raw)
        if checksum != digest(spec):
            issue("task_changed", run)
        elif not receipt_matches(db, run, checksum):
            issue("submission_mismatch", run)
        for item in spec["input_refs"]:
            match = PATTERN.fullmatch(item["path"])
            if not match:
                issue("unknown_reference", run)
                continue
            ref = data.get((match[2], int(match[3])))
            if not ref:
                issue("broken_reference", run)
            elif ref[0] != item["sha256"]:
                issue("version_conflict", run)
            elif ref[1]:
                issue("revoked_dependency", run)
    for run, state, raw in db.execute("SELECT id,state,detail FROM receipts WHERE state IN ('COMPLETED','HOLD')"):
        key = parse(raw).get("artifact")
        if key is None:
            if state == "COMPLETED":
                issue("artifact_unavailable", run)
            continue
        try:
            if type(key) is not str or len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
                raise ValueError()
            objects = root / "objects"
            if link(objects):
                raise ValueError()
            obj = objects / key
            raw = bounded(obj, 1048576)
            if not matches(obj, raw) or digest(parse(raw)) != key:
                raise ValueError()
        except (OSError, ValueError):
            issue("artifact_unavailable", run)
    package_count = 0
    folder = root / "experiences"
    if link(folder):
        issue("unsafe_location", "experiences")
    elif folder.is_dir():
        for sub in folder.iterdir():
            if link(sub) or not sub.is_dir():
                issue("unsafe_location", sub.name)
                continue
            package_count += 1
            try:
                path = sub / "backend.axnode"
                blob = bounded(path, MAX_SIZE)
                container = Container(blob)
                container.verify()
                control = parse(container.load("control", 1))
                try:
                    if control.get("profile") != "axi-transform-v1":
                        for branch in KEYS:
                            schedule(control["graph"], branch)
                except (KeyError, TypeError, ValueError):
                    issue("invalid_graph", sub.name)
                    continue
                sidecar = parse(bounded(sub / "backend.axnode.axi.json", 65536))
                ref = (sidecar["node"], sidecar["version"])
                if ref not in versions:
                    issue("broken_reference", sub.name)
                elif states[ref] in ("revoked", "quarantined"):
                    issue("revoked_dependency", sub.name)
                else:
                    resolve(blob, sidecar, versions[ref])
            except (OSError, ValueError, TypeError, KeyError, RecursionError):
                issue("package_invalid", sub.name)
    sizes = pipeline_sizes(db, tables, issue)
    return {"pipeline_storage": sizes, "checker": "repository-audit.v1", "tasks": tasks, "versions": len(versions),
            "data": len(data), "packages": package_count, "issues": issues,
            "status": "HOLD" if issues else "CLEAN" if tasks else "UNASSESSED"}


def impact(node, version, after=0, limit=50):
    """Compare recorded results with the current approved pure expression without publishing."""
    from .registry import read, state
    from .transform import activation, contract, FAMILY
    from .expression import Program
    from .task import require
    from .backend40 import ERRORS

    require(type(after) is int and 0 <= after < 2**63 and type(limit) is int and 1 <= limit <= 100,
            "invalid impact page")

    def compare(db, root):
        old = read(db, node, version)
        require(old["family"] == FAMILY and old["effect"] == "pure", "pure transform required")
        status = state(db, node, version)
        current = db.execute("SELECT version FROM active WHERE node=?", (node,)).fetchone()
        program = None
        approval = None
        if current and current[0] != version:
            body = read(db, node, current[0])
            require(body["family"] == FAMILY and body["effect"] == "pure"
                    and body["binding"] == old["binding"], "incompatible replacement")
            approval = activation(db, body)
            program = Program(body["plan"]["expression"])
        checksum = digest(old)
        rows = db.execute("""
            WITH events AS (
                SELECT seq,id,state,detail,lag(state) OVER w prev,lag(detail) OVER w metrics
                FROM receipts WINDOW w AS (PARTITION BY id ORDER BY seq))
            SELECT e.seq,e.id,e.metrics,e.detail,t.spec,t.hash FROM events e
            JOIN tasks t ON t.id=e.id
            WHERE e.state='COMPLETED' AND e.prev='EVALUATING' AND e.seq>? ORDER BY e.seq
        """, (after,))
        items = []
        cursor = None
        for seq, run, raw, final, spec, task_hash in rows:
            metrics = parse(raw)
            ref = metrics.get("lock", metrics)
            source = run == old["source_run"]
            pipeline = metrics.get("route") == "PIPELINE" and any(
                s["node"] == node and s["version"] == version for s in metrics["steps"])
            if not source and not pipeline and (metrics.get("route") not in ("AXNODE", "L2", "L0")
                               or ref.get("node") != node or ref.get("version") != version):
                continue
            if len(items) == limit:
                cursor = items[-1]["seq"]
                break
            item = dict(seq=seq, run_id=run, route=metrics["route"], source=source, outcome="UNVERIFIED")
            items.append(item)
            try:
                if not source and not pipeline:
                    require(ref.get("source_sha256", ref.get("digest")) == checksum, "wrong version")
                task = parse(spec)
                require(digest(task) == task_hash and (pipeline or contract(task) == (node, old["binding"]))
                        and "scratch-write" in task["approved_capabilities"], "task mismatch")
                key = parse(final)["artifact"]
                require(type(key) is str and len(key) == 64 and all(c in "0123456789abcdef" for c in key),
                        "invalid artifact")
                objects = root / "objects"
                require(not link(objects), "unsafe directory")
                path = objects / key
                blob = bounded(path, 1048576)
                require(matches(path, blob) and digest(parse(blob)) == key, "artifact mismatch")
                if pipeline:
                    pipeline_impact(db, item, task, metrics["steps"], old, body if program else None, key)
                    continue
                if program is None:
                    item["outcome"] = "NO_REPLACEMENT"
                    continue
                item["outcome"] = "RECHECK_FAILED"
                value = program.run(task["case"])
                item["outcome"] = "SAME" if digest({"value": value}) == key else "CHANGED"
            except (*ERRORS, OSError, AttributeError):
                continue
        return dict(status="REVIEW" if any(r["outcome"] != "SAME" for r in items) else
                    ("MATCH" if items else "EMPTY"), node=node, version=version, version_state=status,
                    replacement=current[0] if program else None, activation=approval,
                    next_after=cursor, items=items)
    return _inspect(compare)


def pipeline_impact(db, item, task, trace, old, replacement, artifact):
    from .graph import pipeline_order, pipeline_bind, load_value
    from .task import require, validate
    from .expression import Program, check
    from .transform import compatible
    validate(task)
    require(task["family"] == "backend.pipeline" and
            pipeline_order(task) == [entry["name"] for entry in trace], "invalid pipeline")
    case = task["case"]
    direct, affected = [], []
    for entry in trace:
        name = entry["name"]
        step = case["steps"][name]
        require((step["node"], step["version"], step["sha256"]) ==
                (entry["node"], entry["version"], entry["digest"]), "step receipt")
        if (step["node"], step["version"]) == (old["node"], old["version"]):
            require(step["sha256"] == digest(old), "dependency receipt")
            direct.append(name)
            affected.append(name)
        elif any("step." + key in step["args"].values() for key in affected):
            affected.append(name)
    require(direct, "no matching stage")
    item.update(direct=direct, affected=affected)
    if not replacement:
        item["outcome"] = "NO_REPLACEMENT"
        return
    values = {}
    changed = []
    for entry in trace:
        name = entry["name"]
        if name in direct:
            body = replacement
        else:
            item["outcome"] = "OTHER_DEPENDENCY_CHANGED"
            body, approval = pipeline_bind(db, task, name)
            if approval != entry["activation"]:
                return
        if name not in affected:
            item["outcome"] = "UNVERIFIED"
            row = db.execute("SELECT value FROM pipeline_values WHERE run=? AND name=? AND signature=?",
                             (item["run_id"], name, entry["signature"])).fetchone()
            require(row, "missing branch")
            value = load_value(db, row[0])
            require(digest(value) == entry["output"], "branch integrity")
        else:
            item["outcome"] = "RECHECK_FAILED"
            args = {}
            for key, edge in case["steps"][name]["args"].items():
                kind, target = edge.split(".")
                args[key] = (values if kind == "step" else case["inputs"])[target]
            require(compatible(body["binding"]["schema"], args), "incompatible input")
            value = Program(body["plan"]["expression"]).run(args)
            if digest(value) != entry["output"]:
                changed.append(name)
        values[name] = value
    item.update(changed=changed, outcome="SAME" if digest({"value": values["finish"]}) == artifact else "CHANGED")


def pipeline_sizes(db, tables, issue):
    """Report JSON payload bytes separately from indexes, task inputs and WAL."""
    from .graph import POOL_PREFIX, load_value, decode_payload
    info = dict(values=0, references=0, shared_objects=0, logical_bytes=0, stored_bytes=0)
    if "pipeline_values" not in tables:
        return info
    count, inline = db.execute("""
        SELECT count(*),coalesce(sum(length(CAST(value AS BLOB))),0)
        FROM pipeline_values WHERE substr(value,1,8) != ?
    """, (POOL_PREFIX,)).fetchone()
    info.update(values=count, logical_bytes=inline, stored_bytes=inline)
    if "pipeline_pool" in tables:
        for key, size in db.execute("SELECT checksum,length(CAST(payload AS BLOB)) FROM pipeline_pool"):
            info["shared_objects"] += 1
            info["stored_bytes"] += size
            try:
                load_value(db, POOL_PREFIX + key)
            except (ValueError, TypeError, RecursionError):
                issue("pipeline_payload_corrupt", "pipeline_pool")
                info["logical_bytes"] = None
    for raw, count in db.execute("""SELECT value,count(*) FROM pipeline_values
                                    WHERE substr(value,1,8)=? GROUP BY value""", (POOL_PREFIX,)):
        info["stored_bytes"] += count * len(raw.encode())
        info["values"] += count
        info["references"] += count
        row = None
        if "pipeline_pool" in tables:
            row = db.execute("SELECT payload FROM pipeline_pool WHERE checksum=?",
                             (raw[len(POOL_PREFIX):],)).fetchone()
        if not row:
            issue("pipeline_payload_missing", "pipeline_values")
            info["logical_bytes"] = None
        elif info["logical_bytes"] is not None:
            info["logical_bytes"] += count * len(decode_payload(row[0]))
    return info


# This view reports receipt outcomes, never inferred correctness. Only display
# fixed labels. Raw task text, exception messages and artifact content stay local.
_FAMILIES = ("backend.transform", "backend.settlement", "backend.pipeline",
             "contract.audit", "qa.python", "frontend.table", "research.evidence", "workflow.events")
_STATES = ("QUEUED", "PRECHECK", "RUNNING", "PAUSE_REQUESTED", "PAUSED", "SUSPENDED",
           "CANCEL_REQUESTED", "EVALUATING", "HOLD", "FAILED", "CANCELLED", "COMPLETED")
_REASONS = ("version_replaced", "settlement_identity_mismatch", "invalid_envelope", "invalid_metadata",
            "envelope_mismatch", "package_mismatch", "contract_changed", "family_changed",
            "missing_registry", "missing_version", "inactive_version", "output_changed", "environment_changed",
            "preflight_result_changed", "retry_plan_changed", "missing_write_grant", "no_approved_expression_or_model", "unsupported_contract",
            "approval_changed", "confirmation_changed", "ValueError", "PermissionError",
            "SyntaxError", "IndentationError", "TabError", "FileNotFoundError", "OSError",
            "FileExistsError", "NotImplementedError", "TimeoutError", "timeout", "oom",
            "unavailable", "fallback_unavailable", "local_model_missing_or_ambiguous", "model_pin_mismatch")


def activity(limit=50, *, before=None, snapshot=None):
    from .task import require
    require(type(limit) is int and 1 <= limit <= 100, "activity page size")
    for value in (before, snapshot):
        require(value is None or type(value) is int and 0 <= value < 2**63, "activity cursor")
    return _inspect(lambda db, root: _activity(db, root, limit, before, snapshot))


def _activity(db, root, limit, before, snapshot):
    from statistics import median
    from .task import require
    ceiling = db.execute("SELECT coalesce(max(seq),0) FROM receipts").fetchone()[0]
    if snapshot is None:
        snapshot = ceiling
    if before is None:
        before = snapshot
    require(before <= snapshot <= ceiling, "activity cursor")
    rows = db.execute("""
        SELECT r.id,r.seq,r.state FROM receipts r WHERE r.seq<=?
          AND r.seq=(SELECT max(x.seq) FROM receipts x WHERE x.id=r.id AND x.seq<=?)
        ORDER BY r.seq DESC LIMIT ?
    """, (before, snapshot, limit+1)).fetchall()
    items = []
    for run, seq, state in rows[:limit]:
        try:
            item = _activity_item(db, root, run, seq, state)
        except (ValueError, OSError, KeyError, TypeError, RecursionError, AttributeError, IndexError):
            item = dict(family="unverified", state="UNVERIFIED", reason="record_mismatch",
                        route=None, model_calls=None, attempt_ns=None)
        item.update(seq=seq, run_id=run if _run_id(run) else None)
        items.append(item)
    grouped = []
    for family in sorted({item["family"] for item in items}):
        group = [item for item in items if item["family"] == family]
        counts = {s: sum(item["state"] == s for item in group)
                  for s in sorted({item["state"] for item in group})}
        calls = [i["model_calls"] for i in group if i["model_calls"] is not None]
        times = sorted(i["attempt_ns"] for i in group if i["attempt_ns"] is not None)
        grouped.append(dict(family=family, total=len(group), states=counts,
                            known_calls=len(calls), model_calls=sum(calls) if calls else None,
                            timed=len(times), median_ns=median(times) if times else None))
    return dict(status="CHECK" if any(x["state"] == "UNVERIFIED" for x in items) else "OK",
                snapshot=snapshot, next_before=rows[limit][1] if len(rows) > limit else None,
                groups=grouped, items=items)


def _run_id(value):
    return type(value) is str and len(value) == 32 and all(c in "0123456789abcdef" for c in value)


def _activity_item(db, root, run, seq, state):
    from .storage import checked_spec, _directory, _file_info
    from .task import require, canonical
    require(_run_id(run) and state in _STATES, "receipt identity")
    task, _ = checked_spec(db, run)
    family = task["family"] if task["family"] in _FAMILIES else "other"
    result = dict(family=family, state=state, reason=None, route=None, model_calls=None, attempt_ns=None)
    if state not in ("COMPLETED", "HOLD", "FAILED", "CANCELLED"):
        return result
    detail = parse(db.execute("SELECT detail FROM receipts WHERE seq=?", (seq,)).fetchone()[0])
    require(type(detail) is dict, "receipt detail")
    metrics = detail
    if "artifact" in detail or state == "COMPLETED":
        key = detail["artifact"]
        require(state in ("COMPLETED", "HOLD") and type(key) is str and len(key) == 64
                and all(c in "0123456789abcdef" for c in key), "artifact")
        previous = db.execute("SELECT state,detail FROM receipts WHERE id=? AND seq<? "
                              "ORDER BY seq DESC LIMIT 1", (run, seq)).fetchone()
        require(previous and previous[0] == "EVALUATING", "evaluation missing")
        metrics = parse(previous[1])
        require((metrics.get("decision") == "HOLD") == (state == "HOLD"), "decision")
        _directory(root / "objects")
        obj = root / "objects" / key
        _file_info(obj)
        raw = bounded(obj, 1048576)
        value = parse(raw)
        require(type(value) is dict and digest(value) == key and raw == canonical(value).encode(),
                "artifact mismatch")
        if state == "HOLD":
            reason = "decision_hold"
            if family == "research.evidence":
                expired, disputed = bool(value.get("expired")), bool(value.get("disputed"))
                reason = ("expired_and_disputed" if expired and disputed else "expired" if expired
                          else "disputed" if disputed else reason)
            elif family == "backend.settlement" and value.get("status") == "HOLD":
                reason = "settlement_conflict"
            result["reason"] = reason
    elif state in ("HOLD", "FAILED"):
        reason = detail.get("reason")
        if type(reason) is str and reason.startswith("fallback_"):
            reason = reason[9:] if reason[9:] in _REASONS else "fallback_unavailable"
        result["reason"] = reason if reason in _REASONS else "other"
    route = metrics.get("route")
    result["route"] = route if route in ("L0", "L1", "L2", "L3", "L4", "L5", "AXNODE", "PIPELINE") else None
    for field, source in (("model_calls", metrics), ("attempt_ns", detail)):
        number = source.get(field)
        require(number is None or type(number) is int and 0 <= number < 2**63, "receipt metric")
        result[field] = number
    return result

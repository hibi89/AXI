"""Read-only consistency checks. No mutation, automatic promotion or network access."""
import sqlite3
from pathlib import Path
from datetime import date

from .assets import today, PATTERN
from .backend import KEYS
from .graph import graph, schedule
from .task import digest, parse
from .storage import matches, check_workspace, RestoreHold, receipt_matches
from .node import Container, bounded, MAX_SIZE, resolve


def link(path):
    return path.is_symlink() or (path.exists() and bool(getattr(path.lstat(), "st_file_attributes", 0) & 1024))


def inspect_store():
    return _inspect(audit)


def _inspect(reader):
    root = Path(".axi")
    path = root / "store.sqlite"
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

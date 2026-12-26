"""Read-only consistency checks. No mutation, automatic promotion or network access."""
import sqlite3
from pathlib import Path
from datetime import date

from .assets import today, PATTERN
from .backend import KEYS
from .graph import graph, schedule
from .task import digest, parse
from .storage import matches, check_workspace, RestoreHold
from .node import Container, bounded, MAX_SIZE, resolve


def link(path):
    return path.is_symlink() or (path.exists() and bool(getattr(path.lstat(), "st_file_attributes", 0) & 1024))


def inspect_store():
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
            return audit(db, root)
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
    for run, raw in db.execute("SELECT id,detail FROM receipts WHERE state IN ('COMPLETED','HOLD')"):
        key = parse(raw).get("artifact")
        if key is None:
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
    return {"checker": "repository-audit.v1", "tasks": tasks, "versions": len(versions),
            "data": len(data), "packages": package_count, "issues": issues,
            "status": "HOLD" if issues else "CLEAN" if tasks else "UNASSESSED"}

"""Pinned synthetic per-vendor unit adjustments. Local registry only."""
from datetime import date, datetime, timezone
import re

from .task import canonical, digest, fields, label, parse, require

SCHEMA = "vendor-unit-adjustment.v1"
PATTERN = re.compile(r"assets/(receipt|vendor_receipt)/([a-z][a-z0-9_-]{0,47})/([1-9][0-9]{0,8})")


def schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS assets(
        asset TEXT, version INTEGER, metadata TEXT NOT NULL, hash TEXT NOT NULL,
        PRIMARY KEY(asset, version))""")
    db.execute("""CREATE TABLE IF NOT EXISTS payloads(
        hash TEXT PRIMARY KEY, data TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS withdrawn(
        asset TEXT, version INTEGER, at TEXT DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(asset,version), FOREIGN KEY(asset,version) REFERENCES assets)""")
    for table in ("assets", "payloads", "withdrawn"):
        for op in ("UPDATE", "DELETE"):
            db.execute(f"""CREATE TRIGGER IF NOT EXISTS immutable_{table}_{op}
                BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT,'immutable asset'); END""")


def today():
    return datetime.now(timezone.utc).date()


def register(spec):
    from .storage import ledger
    fields(spec, "asset_id source observed_at review_at usage_scope schema values")
    for k in ("asset_id", "source", "observed_at", "review_at", "usage_scope", "schema"):
        label(spec[k])
    name = spec["asset_id"]
    require(re.fullmatch("[a-z][a-z0-9_-]{0,47}", name) and spec["schema"] == SCHEMA
            and spec["usage_scope"] == "synthetic" and spec["source"].startswith("synthetic:"),
            "unsupported asset")
    require(date.fromisoformat(spec["observed_at"]) <= today() <= date.fromisoformat(spec["review_at"]),
            "outside review window")
    values = spec["values"]
    require(type(values) is dict and 1 <= len(values) <= 500, "adjustment data")
    for vendor, amount in values.items():
        label(vendor)
        require(type(amount) is int and abs(amount) <= 10**8, "invalid adjustment")
    raw = canonical(values)
    require(len(raw) <= 65536, "asset quota")
    with ledger() as db:
        db.execute("BEGIN IMMEDIATE")
        schema(db)
        version = db.execute("SELECT coalesce(max(version),0)+1 FROM assets WHERE asset=?", (name,)).fetchone()[0]
        meta = {k: v for k, v in spec.items() if k != "values"}
        meta.update(version=version, payload_sha256=digest(values), resolver="sqlite.v1")
        db.execute("INSERT OR IGNORE INTO payloads VALUES(?,?)", (digest(values), raw))
        db.execute("INSERT INTO assets VALUES(?,?,?,?)", (name, version, canonical(meta), digest(meta)))
    return dict(meta, sha256=digest(meta))


def withdraw(name, version):
    from .storage import ledger
    with ledger() as db:
        db.execute("BEGIN IMMEDIATE")
        schema(db)
        db.execute("INSERT INTO withdrawn(asset,version) VALUES(?,?)", (name, version))
    return {"asset_id": name, "version": version, "status": "revoked"}


def reference(meta, branch):
    path = f"assets/{branch}/{meta['asset_id']}/{meta['version']}"
    require(PATTERN.fullmatch(path), "asset selector")
    return {"path": path, "sha256": meta["sha256"], "sensitivity": "synthetic"}


def bindings(task):
    refs = {}
    for item in task["input_refs"]:
        match = PATTERN.fullmatch(item["path"])
        require(match and match[1] not in refs, "ambiguous asset selector")
        refs[match[1]] = (match[2], int(match[3]), item["sha256"])
    require(task["case"]["identity"] in refs, "missing branch binding")
    return refs


def authorize(db, task):
    schema(db)
    refs = bindings(task)
    branch = task["case"]["identity"]
    name, version, checksum = refs[branch]
    row = db.execute("""SELECT metadata,hash FROM assets WHERE asset=? AND version=?
        AND NOT EXISTS(SELECT 1 FROM withdrawn WHERE asset=? AND version=?)""",
                     (name, version, name, version)).fetchone()
    if not row:
        raise PermissionError("missing or withdrawn dependency")
    meta = parse(row[0])
    require(row[1] == checksum == digest(meta) and meta["asset_id"] == name and meta["version"] == version
            and meta["usage_scope"] == "synthetic" and meta["schema"] == SCHEMA, "asset digest")
    if not date.fromisoformat(meta["observed_at"]) <= today() <= date.fromisoformat(meta["review_at"]):
        raise PermissionError("review required")
    return meta


def materialize(db, task):
    if not task["input_refs"]:
        return task, None
    from .backend import validate_case
    if task["family"] != "backend.settlement":
        raise PermissionError("unsupported dependency")
    meta = authorize(db, task)
    payload = db.execute("SELECT data FROM payloads WHERE hash=?", (meta["payload_sha256"],)).fetchone()
    if not payload:
        raise PermissionError("missing payload")
    mapping = parse(payload[0])
    require(digest(mapping) == meta["payload_sha256"], "payload digest")
    rows = []
    for row in task["case"]["rows"]:
        if row["vendor"] not in mapping:
            raise PermissionError("unpriced vendor")
        rows.append(dict(row, cents=row["cents"] + mapping[row["vendor"]]))
    adjusted = validate_case(dict(task["case"], rows=rows))
    lock = dict(asset_id=meta["asset_id"], version=meta["version"], metadata_sha256=digest(meta),
                payload_sha256=meta["payload_sha256"], schema=SCHEMA, input_sha256=digest(task["case"]),
                output_sha256=digest(adjusted), evaluator=task["evaluator_version"],
                branch=adjusted["identity"], environment=task["environment_fingerprint"])
    return dict(task, case=adjusted, input_refs=[]), lock


def catalog():
    from .storage import ledger
    with ledger() as db:
        schema(db)
        entries = db.execute("""SELECT metadata,hash,at FROM assets LEFT JOIN withdrawn
            USING(asset,version) ORDER BY asset,version""")
        return [dict(parse(meta), sha256=sha, revoked_at=at) for meta, sha, at in entries]

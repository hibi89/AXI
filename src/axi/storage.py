"""Operator-owned state. No external executable or user-provided workspace roots."""
import hashlib
import os
import sqlite3
import stat
from threading import RLock
import uuid
import time
from contextlib import contextmanager
from pathlib import Path

from .model import ModelError
from .task import canonical, digest, parse, relative, require, validate


def safe_dir(path):
    path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 1024,
            "workspace link or reparse point")
    return path


def publish(root, name, data):
    """Create only, never replace existing paths. POSIX traversal stays fd-relative."""
    parts = relative(name).parts
    require(len(data) <= 1048576, "output quota")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    if os.name == "nt":
        current = safe_dir(root)
        for part in parts[:-1]:
            current = safe_dir(current / part)
        fd = os.open(current / parts[-1], flags, 0o600)
    else:
        access = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
        parent = os.open(root, access)
        try:
            for part in parts[:-1]:
                try:
                    os.mkdir(part, 0o700, dir_fd=parent)
                except FileExistsError:
                    pass
                child = os.open(part, access, dir_fd=parent)
                os.close(parent)
                parent = child
            fd = os.open(parts[-1], flags | os.O_NOFOLLOW, 0o600, dir_fd=parent)
        finally:
            os.close(parent)
    with os.fdopen(fd, "wb") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())


class Broker:
    def __init__(self, root, task):
        self.root = root
        self.task = validate(task)

    def execute(self, operation, name, value):
        if (operation != "scratch-write" or operation not in self.task["approved_capabilities"]
                or name not in self.task["constraints"]["allowed_paths"]):
            raise PermissionError("operation outside grant")
        require(type(value) is dict, "object required")
        data = canonical(value).encode()
        publish(self.root, name, data)
        return hashlib.sha256(data).hexdigest()


# SQLite can unlink WAL sidecars on last close. Do not race that transition
# against same-process path checks. Never hold this lock across a transaction.
_connection_boundary = RLock()


@contextmanager
def _store():
    root = safe_dir(Path(".axi"))
    dbpath = root / "store.sqlite"
    with _connection_boundary:
        for suffix in ("", "-shm", "-wal", "-journal"):
            path = root / (dbpath.name + suffix)
            if os.path.lexists(path):
                st = path.lstat()
                require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1
                        and not getattr(st, "st_file_attributes", 0) & 1024, "unsafe database")
        db = sqlite3.connect(dbpath, timeout=10)
    try:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        require(version in (0, 1), "unsupported ledger")
        if not version:
            db.execute("CREATE TABLE tasks(id TEXT PRIMARY KEY, spec TEXT NOT NULL, hash TEXT NOT NULL)")
            db.execute("CREATE TABLE receipts(seq INTEGER PRIMARY KEY, id TEXT REFERENCES tasks, "
                       "state TEXT NOT NULL, detail TEXT NOT NULL, at TEXT DEFAULT CURRENT_TIMESTAMP)")
            for op in ("UPDATE", "DELETE"):
                db.execute(f"CREATE TRIGGER immutable_{op} BEFORE {op} ON receipts "
                           "BEGIN SELECT RAISE(ABORT,'immutable receipt'); END")
            db.execute("PRAGMA user_version=1")
            _enroll(db)
        db.commit()
        with db:
            yield db
    finally:
        with _connection_boundary:
            db.close()


class RouteHold(PermissionError):
    """A local route was unavailable. Persist a reason without fabricating output."""


class ReplacedPackage(ValueError):
    """Valid package superseded by another active version of the same node."""


class PackageInvalid(ValueError):
    """A specific AXNODE file or metadata check failed."""


class PackageHold(PermissionError):
    """The AXNODE approval is no longer the one recorded at the start."""


class RestoreHold(PermissionError):
    pass


def _location(staged=None):
    path = Path(".axi/store.sqlite").resolve()
    info = (staged if staged is not None else path).stat()
    return digest([os.path.normcase(str(path)), str(info.st_dev), str(info.st_ino)])


def _enroll(db):
    db.execute("""CREATE TABLE workspace_bindings(
        seq INTEGER PRIMARY KEY, lineage TEXT NOT NULL, location TEXT NOT NULL,
        approved TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    for op in ("DELETE", "UPDATE"):
        db.execute(f"""CREATE TRIGGER immutable_binding_{op} BEFORE {op} ON workspace_bindings
                       BEGIN SELECT RAISE(ABORT,'immutable binding'); END""")
    db.execute("INSERT INTO workspace_bindings(lineage,location) VALUES(?,?)",
               (uuid.uuid4().hex, _location()))


def _binding(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='workspace_bindings'").fetchone():
        return None
    row = db.execute("SELECT lineage,location,seq FROM workspace_bindings ORDER BY seq DESC LIMIT 1").fetchone()
    if not row:
        raise RestoreHold("missing_binding")
    return row


def _authority(db, binding):
    # Do not include task contents, paths or private operator notes in the exported receipt.
    h = hashlib.sha256(canonical(["authority.v1", *binding]).encode())
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for table, columns, order in (
            ("versions", "node,version,body,hash", "node,version"),
            ("changes", "seq,node,version,action,evidence", "seq"),
            ("active", "node,version", "node"),
            ("assets", "asset,version,metadata,hash", "asset,version"),
            ("result_reviews", "seq,lookup,source,artifact,through_date,allowed", "seq"),
            ("withdrawn", "asset,version", "asset,version")):
        if table not in tables:
            continue
        for row in db.execute(f"SELECT {columns} FROM {table} ORDER BY {order}"):
            if table in ("versions", "assets"):
                require(digest(parse(row[2])) == row[3], "authority content mismatch")
            h.update(canonical([table, *row]).encode())
    return h.hexdigest()


def check_workspace(db):
    binding = _binding(db)
    if not binding:
        raise RestoreHold("legacy_enrollment_required")
    if binding[1] != _location():
        raise RestoreHold("workspace_moved")


@contextmanager
def ledger():
    with _store() as db:
        check_workspace(db)
        db.execute("CREATE INDEX IF NOT EXISTS receipt_run_seq ON receipts(id,seq)")
        yield db


def _bind_copy(db, binding, expected, location):
    if binding[1] == location:
        raise RestoreHold("already_bound")
    if expected != _authority(db, binding):
        raise RestoreHold("authority_mismatch")
    require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            and not db.execute("PRAGMA foreign_key_check").fetchone(), "damaged ledger")
    db.execute("INSERT INTO workspace_bindings(lineage,location,approved) VALUES(?,?,?)",
               (binding[0], location, expected))
    return _binding(db)


def workspace_authority(*, enroll=False, expected=None):
    """Issue on the trusted source or bind an exact copy in one write transaction."""
    require(Path(".axi/store.sqlite").is_file(), "missing ledger")
    with _store() as db:
        db.execute("BEGIN IMMEDIATE")
        binding = _binding(db)
        if binding is None:
            if not enroll or expected is not None:
                raise RestoreHold("legacy_enrollment_required")
            _enroll(db)
            binding = _binding(db)
        elif enroll:
            raise RestoreHold("already_enrolled")
        moved = binding[1] != _location()
        if expected is None and moved:
            raise RestoreHold("workspace_moved")
        if expected is not None:
            binding = _bind_copy(db, binding, expected, _location())
        return dict(status="BOUND" if expected is not None else "CURRENT",
                    authority=_authority(db, binding), generation=binding[2])


def record(db, run, state, detail):
    db.execute("INSERT INTO receipts(id,state,detail) VALUES(?,?,?)", (run, state, canonical(detail)))


def receipt_matches(db, run, checksum):
    first = db.execute("SELECT state,detail FROM receipts WHERE id=? ORDER BY seq LIMIT 1",
                       (run,)).fetchone()
    if not first or first[0] != "QUEUED":
        return False
    detail = parse(first[1])
    return type(detail) is dict and detail.get("task_digest") == checksum


def checked_spec(db, run):
    row = db.execute("SELECT spec,hash FROM tasks WHERE id=?", (run,)).fetchone()
    require(row, "unknown run")
    task = validate(parse(row[0]))
    require(digest(task) == row[1], "task changed")
    require(receipt_matches(db, run, row[1]),
            "pipeline task changed" if task["family"] == "backend.pipeline" else "submission changed")
    return task, row[1]


def _enqueue(db, spec, **origin):
    run = uuid.uuid4().hex
    checksum = digest(spec)
    db.execute("INSERT INTO tasks VALUES(?,?,?)", (run, canonical(spec), checksum))
    record(db, run, "QUEUED", dict(task_digest=checksum, **origin))
    return run


def submit(spec):
    validate(spec)
    with ledger() as db:
        return _enqueue(db, spec)


def _first_receipt(db, run):
    return parse(db.execute("SELECT detail FROM receipts WHERE id=? ORDER BY seq LIMIT 1",
                            (run,)).fetchone()[0])


def _held_origin(db, source):
    task, checksum = checked_spec(db, source)
    last = db.execute("SELECT seq,state,detail FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 1",
                      (source,)).fetchone()
    require(last and last[1] == "HOLD", "held run required")
    return task, checksum, last[0], parse(last[2])


def _retry_candidate(db, source, approve=None, checked=None):
    from .transform import _lookup, retry_plan
    task, checksum, seq, detail = _held_origin(db, source)
    original = _first_receipt(db, source)
    if "retry_source" in original:
        return dict(status="HOLD", reason="use_original", source=original["retry_source"])
    if task["family"] != "backend.transform" or "artifact" in detail:
        return dict(status="HOLD", reason="review_input")
    if "scratch-write" not in task["approved_capabilities"]:
        return dict(status="HOLD", reason="missing_write_grant")
    reason = detail.get("reason")
    if not (detail.get("selection") == "auto.v1" and isinstance(reason, str)
            and (reason == "no_approved_expression_or_model" or reason.startswith("fallback_"))):
        return dict(status="HOLD", reason="review_input")
    previous = 0
    pattern = '%"retry_source":"' + source + '"%'
    for child, raw in db.execute("SELECT id,detail FROM receipts WHERE state='QUEUED' "
                                 "AND detail LIKE ? ORDER BY seq DESC", (pattern,)):
        if parse(raw).get("retry_source") != source:
            continue
        require(checked_spec(db, child)[1] == checksum, "linked task changed")
        last, state = db.execute("SELECT seq,state FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 1",
                                 (child,)).fetchone()
        previous = max(previous, last)
        if state not in ("FAILED", "HOLD", "CANCELLED"):
            return dict(status="EXISTING", run_id=child, state=state)
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='active'").fetchone():
        return dict(status="HOLD", reason="not_promoted")
    body, activation, hit = _lookup(db, task, True)
    if body is None:
        return dict(status="HOLD", reason="not_promoted")
    plan = retry_plan(body, activation, hit)
    if checked is None:
        from .transform import preflight
        checked = preflight(task, body, hit)
        if checked["status"] != "PASS":
            return dict(status="HOLD", reason=checked["reason"], check=checked)
    token = digest(["retry.v2", _binding(db), source, seq, checksum, previous, plan, checked["result_digest"]])
    if approve is None:
        return dict(status="READY", source=source, plan=plan, check=checked, evidence=token)
    if approve != token:
        return dict(status="HOLD", reason="refresh_required")
    run = _enqueue(db, task, retry_source=source, retry_seq=seq, retry_plan=plan,
                   retry_check=checked, evidence=token)
    return dict(status="QUEUED", source=source, run_id=run, plan=plan, check=checked)


def retry_held(source, *, approve=None):
    from .audit import _inspect
    require(type(source) is str and len(source) == 32 and all(c in "0123456789abcdef" for c in source),
            "invalid run")
    if approve is not None:
        require(type(approve) is str and len(approve) == 64, "retry evidence")
    # Evaluate only on a read snapshot. Recheck all mutable inputs and the
    # operator's token in the short writer transaction, including competing retries.
    candidate = _inspect(lambda db, root: _retry_candidate(db, source))
    if approve is not None and candidate.get("issues") == [{"code": "invalid_store", "subject": "ledger"}]:
        raise ValueError("invalid retry ledger")
    if approve is None or candidate["status"] != "READY":
        return candidate
    if candidate["evidence"] != approve:
        return dict(status="HOLD", reason="refresh_required")
    with ledger() as db:
        db.execute("BEGIN IMMEDIATE")
        return _retry_candidate(db, source, approve, candidate["check"])


def scan_held(limit=10, before=None):
    from .audit import _inspect, _run_id
    require(type(limit) is int and 1 <= limit <= 25, "scan size")
    require(before is None or type(before) is int and 0 < before < 2**63, "scan cursor")

    def read_page(db, root):
        rows = db.execute("""SELECT r.seq,r.id FROM receipts r
                  WHERE r.state='HOLD' AND r.seq<? AND NOT EXISTS (
                      SELECT 1 FROM receipts x WHERE x.id=r.id AND x.seq>r.seq)
                  ORDER BY r.seq DESC LIMIT ?""",
                  (before if before is not None else 2**63-1, limit+1)).fetchall()
        items = []
        for seq, source in rows[:limit]:
            try:
                require(_run_id(source), "invalid source")
                candidate = _retry_candidate(db, source)
            except (ValueError, OSError, TypeError, LookupError, AttributeError, RecursionError):
                candidate = dict(status="HOLD", reason="record_mismatch")
            items.append(dict(held_id=source if _run_id(source) else None, seq=seq, **candidate))
        return dict(status="OK", items=items, ready=sum(x["status"] == "READY" for x in items),
                    next_before=rows[limit-1][0] if len(rows)>limit else None)
    return _inspect(read_page)


def _retry_parent(db, origin, checksum):
    _, expected, seq, _ = _held_origin(db, origin["retry_source"])
    require(expected == checksum and seq == origin["retry_seq"], "retry source changed")


def _workflow_source(db, parent):
    from .domains import solve_domain
    from .node import bounded
    task, checksum = checked_spec(db, parent)
    require(task["family"] == "workflow.events" and current_state(db, parent) == "COMPLETED",
            "completed workflow required")
    detail = parse(db.execute("SELECT detail FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 1",
                              (parent,)).fetchone()[0])
    result, _ = solve_domain(task)
    key = digest(result)
    require(detail.get("artifact") == key, "workflow source receipt")
    objects = Path(".axi/objects")
    _directory(objects)
    path = objects / key
    _file_info(path)
    expected = canonical(result).encode()
    require(bounded(path, 1048576) == expected and matches(path, expected), "workflow source artifact")
    return task, checksum, key, result


def check_workflow_link(db, run, task):
    origin = parse(db.execute("SELECT detail FROM receipts WHERE id=? ORDER BY seq LIMIT 1",
                              (run,)).fetchone()[0])
    if "workflow_parent" not in origin:
        return
    source, checksum, key, _ = _workflow_source(db, origin["workflow_parent"])
    prefix = source["case"]["events"]
    events = task["case"]["events"]
    require(task == dict(source, case=dict(events=events)) and len(events) > len(prefix)
            and events[:len(prefix)] == prefix and origin["parent_digest"] == checksum
            and origin["parent_result"] == key and origin["batch_digest"] == digest(dict(events=events[len(prefix):])),
            "workflow history changed")


def append_workflow(parent, batch):
    """Append a bounded event batch to one verified history without external effects."""
    from .domains import workflow
    from .task import fields
    fields(batch, "events")
    events = batch["events"]
    require(type(events) is list and events and len(canonical(batch)) <= 65536, "invalid batch")
    require(type(parent) is str and len(parent) == 32 and all(c in "0123456789abcdef" for c in parent),
            "invalid parent")
    with ledger() as db:
        db.execute("BEGIN IMMEDIATE")
        task, checksum, key, baseline = _workflow_source(db, parent)
        incoming = digest(batch)
        # The immutable first receipt is the link. Serializing the lookup and
        # enqueue prevents two active successors even with multiple processes.
        pattern = '%"workflow_parent":"' + parent + '"%'
        for run, raw in db.execute("SELECT id,detail FROM receipts WHERE state='QUEUED' "
                                   "AND detail LIKE ? ORDER BY seq DESC", (pattern,)):
            origin = parse(raw)
            if origin.get("workflow_parent") != parent or current_state(db, run) in ("CANCELLED", "FAILED", "HOLD"):
                continue
            existing, _ = checked_spec(db, run)
            require(origin["parent_digest"] == checksum and origin["parent_result"] == key,
                    "workflow link changed")
            if origin["batch_digest"] != incoming:
                return dict(status="CONFLICT", run_id=run)
            require(existing == dict(task, case=dict(events=task["case"]["events"] + events)),
                    "workflow child changed")
            return dict(status="EXISTING", run_id=run)
        combined = dict(task, case=dict(events=task["case"]["events"] + events))
        require(len(canonical(combined)) <= 65536, "workflow history limit")
        result = workflow(combined["case"])
        added = result["applied"] - baseline["applied"]
        counts = dict(added=added, duplicates=len(events) - added)
        if not added:
            return dict(status="UNCHANGED", run_id=parent, **counts)
        validate(combined)
        run = _enqueue(db, combined, workflow_parent=parent, parent_digest=checksum,
                       parent_result=key, batch_digest=incoming, **counts)
        return dict(status="QUEUED", run_id=run, **counts)


def queue_page(db, before=None, snapshot=None, limit=50):
    """Page by most recent activity as of the same receipt across all pages."""
    require(type(limit) is int and 1 <= limit <= 100, "queue size")
    ceiling = db.execute("SELECT coalesce(max(seq),0) FROM receipts").fetchone()[0]
    if snapshot is None:
        snapshot = ceiling
    if before is None:
        before = snapshot
    require(type(snapshot) is int and type(before) is int and 0 <= before <= snapshot <= ceiling,
            "queue cursor")
    rows = db.execute("""
        SELECT r.seq,r.id,r.state,t.spec FROM receipts r
        JOIN tasks t ON t.id=r.id
        WHERE r.seq<=? AND r.seq=(SELECT max(x.seq) FROM receipts x WHERE x.id=r.id AND x.seq<=?)
        ORDER BY r.seq DESC LIMIT ?
    """, (before, snapshot, limit+1)).fetchall()
    return dict(snapshot=snapshot, next_before=rows[limit][0] if len(rows)>limit else None,
                items=[dict(seq=seq, run_id=run, state=state, family=parse(raw)["family"])
                       for seq,run,state,raw in rows[:limit]])


def report(run):
    with ledger() as db:
        rows = db.execute("SELECT seq,state,detail,at FROM receipts WHERE id=? ORDER BY seq", (run,))
        events = [dict(seq=n, state=s, detail=parse(d), utc=t) for n,s,d,t in rows]
    require(events, "unknown run")
    return {"run_id": run, "events": events}


@contextmanager
def exclusive(run):
    require(type(run) is str and len(run) == 32 and all(x in "0123456789abcdef" for x in run),
            "invalid run")
    locks = safe_dir(safe_dir(Path(".axi")) / "locks")
    name = locks / run
    if os.path.lexists(name):
        info = name.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                and not getattr(info, "st_file_attributes", 0) & 1024, "lock file")
    with name.open("a+b") as handle:
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def matches(path, data):
    info = path.lstat()
    return (stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and not getattr(info, "st_file_attributes", 0) & 1024
            and info.st_size == len(data) and path.read_bytes() == data)


def execute_package(run, solve, *, resume, lock, precheck=None):
    """Give the built-in AXNODE solver the current ledger, never a model or external program."""
    with exclusive(run), ledger() as db:
        result = _claimed(db, run, solve, None, resume, lock, None, package=True,
                          precheck=precheck)
        # Raise only after the transaction containing the refusal has committed.
        if isinstance(result, (PackageHold, PackageInvalid, ReplacedPackage)):
            raise result
        return result


def execute(run, solve, model=None, *, resume=False, lock=None, select_model=None):
    require(select_model is None or (model is None and not resume and lock is None),
            "automatic routing cannot override a pinned execution")
    # Keep one connection for this attempt. Each block still commits independently.
    # No transaction is held during solver or model calls.
    with exclusive(run), ledger() as db:
        return _claimed(db, run, solve, model, resume, lock, select_model)


def _package_epoch(db, lock):
    # A file supplies lookup keys only. The solver still validates both files and the active body.
    if not isinstance(lock, dict) or not isinstance(lock.get("node"), str):
        return None
    version = lock.get("version")
    if type(version) is not int or not 0 < version < 2**63:
        return None
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='changes'").fetchone():
        return None
    row = db.execute("SELECT seq FROM changes WHERE node=? AND version=? ORDER BY seq DESC LIMIT 1",
                     (lock["node"], version)).fetchone()
    return row[0] if row else None


def _claimed(db, run, solve, model, resume, lock, select_model, *, package=False, precheck=None):
    with db:
        db.execute("BEGIN IMMEDIATE")
        task, checksum = checked_spec(db, run)
        state = db.execute("SELECT state FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 1",
                           (run,)).fetchone()[0]
        retry = _first_receipt(db, run) if task["family"] == "backend.transform" else {}
        if "retry_source" in retry:
            require(select_model is not None, "use automatic mode for approved retry")
            _retry_parent(db, retry, checksum)
        if task["family"] == "workflow.events":
            check_workflow_link(db, run, task)
        pipeline = task["family"] == "backend.pipeline"
        if pipeline:
            require(lock == ({"kind": "pipeline-resume.v1"} if resume else None), "pipeline mode")
            lock = {"kind": "pipeline-resume.v1", "task": checksum}
        elif resume:
            require(lock != {"kind": "pipeline-resume.v1"}, "not a pipeline")
        if resume:
            require(lock and state in ("RUNNING", "FAILED", "EVALUATING"), "not recoverable")
            original = db.execute("SELECT detail FROM receipts WHERE id=? AND state='RUNNING' "
                                  "ORDER BY seq LIMIT 1", (run,)).fetchone()
            require(original and parse(original[0]).get("package") == digest(lock), "lock mismatch")
        else:
            require(state == "QUEUED", "run already claimed")
        record(db, run, "PRECHECK", {"policy": "synthetic-v1"})
        if package and precheck is not None and not resume:
            check_start = time.perf_counter_ns()
            try:
                precheck(db, task)
            except (PackageHold, PackageInvalid, ReplacedPackage) as exc:
                record(db, run, "FAILED" if isinstance(exc, PackageInvalid) else "HOLD",
                       dict(reason=str(exc), selection="AXNODE", stage="PRECHECK",
                            model_calls=0, usage=[], attempt_ns=time.perf_counter_ns()-check_start))
                return exc
        running = {"package": digest(lock) if lock else None}
        if package:
            epoch = parse(original[0]).get("node_activation") if resume else _package_epoch(db, lock)
            running["node_activation"] = epoch
        if pipeline:
            running["recovery"] = resume
        record(db, run, "RUNNING", running)
    started = time.perf_counter_ns()
    try:
        root = safe_dir(Path(".axi/workspaces")) / run
        if resume:
            safe_dir(root)
        else:
            root.mkdir(mode=0o700)
        from .assets import authorize, materialize
        if select_model is not None and "retry_source" not in retry:
            model = select_model(task["family"])
        if model is not None and task["input_refs"]:
            raise PermissionError("asset not approved for model input")
        with db:
            gate(db, run)
            prepared, asset_lock = materialize(db, task)
        before = time.perf_counter_ns()
        if "retry_source" in retry:
            from .transform import run as transform_run
            result, metrics = transform_run(prepared, automatic=True, connection=db,
                                            expected_plan=retry["retry_plan"])
            metrics.update(selection="auto.v1", selection_reason="approved_retry")
        elif package:
            result, metrics = solve(prepared, db, epoch)
        else:
            result, metrics = solve(prepared, model, db) if select_model is not None else solve(prepared)
        intermediates = metrics.pop("_pipeline_values", None)
        metrics["solve_ns"] = time.perf_counter_ns() - before
        if asset_lock:
            metrics["asset_lock"] = asset_lock
        with db:
            gate(db, run)
            record(db, run, "EVALUATING", metrics)
        with db:
            db.execute("BEGIN IMMEDIATE")
            require(checked_spec(db, run)[1] == checksum, "submission changed during execution")
            if "retry_source" in retry:
                _retry_parent(db, retry, checksum)
                if "retry_check" in retry and digest(result) != retry["retry_check"]["result_digest"]:
                    raise RouteHold("preflight_result_changed")
                from .transform import _lookup, retry_plan
                if retry_plan(*_lookup(db, task, True)) != retry["retry_plan"]:
                    raise RouteHold("retry_plan_changed")
            if task["family"] == "workflow.events":
                check_workflow_link(db, run, task)
            if asset_lock:
                require(digest(authorize(db, task)) == asset_lock["metadata_sha256"], "asset changed")
            if metrics["route"] == "PIPELINE":
                from .graph import commit_pipeline
                commit_pipeline(db, run, task, metrics["steps"], intermediates)
            if metrics["route"] in ("L0", "L2", "AXNODE"):
                from .registry import read, state
                ref = metrics.get("lock", metrics)
                body = read(db, ref["node"], ref["version"])
                if (state(db, body["node"], body["version"]) != "promoted" or
                        digest(body) != ref.get("source_sha256", ref.get("digest"))):
                    raise PermissionError("experience changed before output")
                if "activation" in metrics:
                    from .transform import activation, confirmed
                    seq = activation(db, body)
                    if seq != metrics["activation"]:
                        if package:
                            raise PackageHold("node_activation_changed")
                        raise RouteHold("approval_changed")
                    if metrics["route"] == "L0":
                        hit = confirmed(db, task, body, seq)
                        if not hit or hit[1] != metrics["reuse"] or digest(result) != hit[1]["artifact"]:
                            raise RouteHold("confirmation_changed")
            path = task["output_schema"]["path"]
            raw = canonical(result).encode()
            try:
                sha = Broker(root, task).execute("scratch-write", path, result)
            except FileExistsError:
                if not resume:
                    raise
                sha = digest(result)
            require(matches(root / path, raw), "output mismatch")
            objects = safe_dir(Path(".axi/objects"))
            try:
                publish(objects, sha, canonical(result).encode())
            except FileExistsError:
                existing = objects / sha
                require(matches(existing, raw), "object conflict")
            record(db, run, "HOLD" if metrics.get("decision") == "HOLD" else "COMPLETED", {"artifact": sha, "path": path,
                   "attempt_ns": time.perf_counter_ns() - started})
    except Exception as exc:
        with db:
            db.execute("BEGIN IMMEDIATE")
            cancelled = current_state(db, run) == "CANCEL_REQUESTED"
            target = "HOLD" if isinstance(exc, (PermissionError, NotImplementedError)) else "FAILED"
            detail = dict(reason=str(exc) if isinstance(exc, (ModelError, RouteHold, PackageHold)) else type(exc).__name__,
                          attempt_ns=time.perf_counter_ns() - started,
                          usage=model.history if model else [])
            if model is not None or select_model is not None:
                detail["model_calls"] = len(detail["usage"])
            if package:
                detail.update(selection="AXNODE", model_calls=0)
            if isinstance(exc, RouteHold):
                detail.update(selection="auto.v1", model_calls=len(detail["usage"]))
            if pipeline and (cancelled or target == "HOLD"):
                clear_pipeline(db, run)
            record(db, run, "CANCELLED" if cancelled else target, detail)
        if not cancelled and not isinstance(exc, RouteHold) and not (select_model is not None and target == "HOLD"):
            raise
    return report(run)


def transition(run, target):
    allowed = {"QUEUED": {"PAUSED", "CANCELLED"}, "PAUSED": {"QUEUED", "CANCELLED"}}
    with exclusive(run), ledger() as db:
        db.execute("BEGIN IMMEDIATE")
        current = db.execute("SELECT state FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 1",
                             (run,)).fetchone()
        require(current and target in allowed.get(current[0], set()), "invalid queue transition")
        record(db, run, target, {"operator": "local"})


class Cancelled(Exception):
    pass


def current_state(db, run):
    row = db.execute("SELECT state FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 1", (run,)).fetchone()
    require(row, "unknown run")
    return row[0]


def clear_pipeline(db, run):
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pipeline_progress'").fetchone():
        db.execute("DELETE FROM pipeline_progress WHERE run=?", (run,))


def control(run, action):
    transitions = {
        "pause": {"QUEUED": "PAUSED", "RUNNING": "PAUSE_REQUESTED"},
        "resume": {"PAUSED": "QUEUED", "SUSPENDED": "RUNNING", "PAUSE_REQUESTED": "RUNNING"},
        "cancel": {"QUEUED": "CANCELLED", "PAUSED": "CANCELLED", "RUNNING": "CANCEL_REQUESTED",
                   "PAUSE_REQUESTED": "CANCEL_REQUESTED", "SUSPENDED": "CANCEL_REQUESTED"},
    }
    with ledger() as db:
        db.execute("BEGIN IMMEDIATE")
        previous = current_state(db, run)
        if previous == "CANCEL_REQUESTED" and action == "cancel":
            target = previous
        else:
            target = transitions.get(action, {}).get(previous)
            require(target, "transition not allowed")
            record(db, run, target, {"operator": "local", "action": action})
    if target == "CANCEL_REQUESTED":
        # A crashed worker cannot acknowledge a request. Only claim its abandoned
        # run after obtaining the same process lock as execute().
        try:
            with exclusive(run), ledger() as db:
                db.execute("BEGIN IMMEDIATE")
                target = current_state(db, run)
                if target == "CANCEL_REQUESTED":
                    clear_pipeline(db, run)
                    record(db, run, "CANCELLED", {"reason": "worker no longer holds lock"})
                    target = "CANCELLED"
        except (BlockingIOError, PermissionError):
            pass
    return {"run_id": run, "state": target}


def gate(db, run):
    """Hold a write lock on return. Never sleep inside a transaction."""
    import time
    while True:
        if not db.in_transaction:
            db.execute("BEGIN IMMEDIATE")
        state = current_state(db, run)
        if state == "RUNNING":
            return
        if state == "CANCEL_REQUESTED":
            raise Cancelled()
        if state == "PAUSE_REQUESTED":
            record(db, run, "SUSPENDED", {"boundary": "before step or evaluation"})
        else:
            require(state == "SUSPENDED", "inactive job")
        db.commit()
        time.sleep(0.1)


# Portable snapshots are intended for a trusted, quiescent synthetic workspace.
# SQLite copies its own committed pages. Raw WAL/SHM files are never transported.
def _directory(path):
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 1024,
            "unsafe snapshot directory")


def _file_info(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
            and not getattr(info, "st_file_attributes", 0) & 1024, "unsafe snapshot file")
    return info


def _copy_checked(path, target=None):
    from contextlib import nullcontext
    info = _file_info(path)
    h = hashlib.sha256()
    size = 0
    with path.open("rb") as source, (target.open("xb") if target else nullcontext()) as output:
        require(os.path.samestat(info, os.fstat(source.fileno())), "snapshot file replaced")
        while True:
            block = source.read(1 << 20)
            if not block:
                break
            size += len(block)
            require(size <= info.st_size, "snapshot file grew")
            h.update(block)
            if output is not None:
                output.write(block)
        if output is not None:
            output.flush()
            os.fsync(output.fileno())
    after = _file_info(path)
    require(size == info.st_size and info.st_mtime_ns == after.st_mtime_ns
            and os.path.samestat(info, after), "snapshot source changed")
    return [size, h.hexdigest()]


def _tree(root, destination=None, workspace=False):
    _directory(root)
    dirs, files, seen = [], {}, set()
    pending = [root]
    while pending:
        parent = pending.pop()
        _directory(parent)
        for path in parent.iterdir():
            name = path.relative_to(root).as_posix()
            relative(name)
            require(name.casefold() not in seen and len(seen) < 50000, "ambiguous or oversized tree")
            seen.add(name.casefold())
            target = destination / name if destination else None
            if stat.S_ISDIR(path.lstat().st_mode):
                _directory(path)
                if target:
                    target.mkdir(mode=0o700)
                pending.append(path)
                dirs.append(name)
            elif workspace and name in ("store.sqlite", "store.sqlite-shm", "store.sqlite-wal",
                                       "store.sqlite-journal"):
                _file_info(path)
            else:
                files[name] = _copy_checked(path, target)
    return dict(dirs=sorted(dirs), files=files)


def _verify_db(db, expected):
    binding = _binding(db)
    require(binding and _authority(db, binding) == expected, "authority mismatch")
    require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)] and
            db.execute("PRAGMA foreign_key_check").fetchone() is None, "ledger damaged")


def _snapshot_manifest(folder, *, compare_only=False):
    from contextlib import closing
    root = Path(".axi")
    _directory(root)
    path = root / "store.sqlite"
    _file_info(path)
    for suffix in ("-shm", "-wal", "-journal"):
        item = root / (path.name + suffix)
        if os.path.lexists(item):
            _file_info(item)
    data = folder / "data"
    uri = path.resolve().as_uri()
    with closing(sqlite3.connect(uri+"?mode=rw", uri=True, timeout=2)) as guard:
        guard.execute("BEGIN IMMEDIATE")
        check_workspace(guard)
        authority = _authority(guard, _binding(guard))
        folder.mkdir(mode=0o700)
        data.mkdir(mode=0o700)
        before = _tree(root, None if compare_only else data, workspace=True)
        dest = data / path.name
        with closing(sqlite3.connect(uri+"?mode=ro", uri=True)) as source, \
                closing(sqlite3.connect(dest)) as out:
            source.backup(out)
            require(out.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete", "snapshot journal")
            _verify_db(out, authority)
        require(before == _tree(root, workspace=True), "source changed during backup")
        before["files"][path.name] = _copy_checked(dest)
        if not compare_only:
            require(before == _tree(data), "snapshot copy mismatch")
    return dict(format="axi-snapshot-v1", authority=authority, **before)


def departure_check(evidence, authority):
    """Compare the original workspace to a separately retained outbound receipt."""
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(prefix="AXI-compare-", dir=".") as scratch:
        manifest = _snapshot_manifest(Path(scratch) / "probe", compare_only=True)
        if manifest["authority"] != authority:
            raise RestoreHold("departure_authority_mismatch")
        if digest(manifest) != evidence:
            raise RestoreHold("departure_contents_mismatch")
        return dict(status="UNCHANGED", files=len(manifest["files"]))


def snapshot_create():
    folder = Path("AXI-backup-" + uuid.uuid4().hex)
    manifest = _snapshot_manifest(folder)
    authority = manifest["authority"]
    raw = canonical(manifest).encode()
    require(len(raw) <= 16 << 20, "snapshot inventory size")
    with (folder / "inventory.json").open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return dict(status="CREATED", folder=str(folder), evidence=digest(manifest), authority=authority,
                files=len(manifest["files"]), bytes=sum(row[0] for row in manifest["files"].values()))


def _verified_snapshot(folder, evidence, authority):
    from .node import bounded
    _directory(folder)
    require({p.name for p in folder.iterdir()} == {"inventory.json", "data"}, "snapshot layout")
    inventory = folder / "inventory.json"
    _file_info(inventory)
    raw = bounded(inventory, 16 << 20)
    if hashlib.sha256(raw).hexdigest() != evidence:
        raise RestoreHold("snapshot_inventory_changed")
    meta = parse(raw)
    require(meta["format"] == "axi-snapshot-v1", "unknown backup")
    if meta["authority"] != authority:
        raise RestoreHold("authority_mismatch")
    tree = {key: meta[key] for key in ("dirs", "files")}
    data = folder / "data"
    if _tree(data) != tree:
        raise RestoreHold("snapshot_contents_changed")
    return tree


def _transfer_folder(path):
    raw = str(path)
    if raw.startswith(("//", "\\\\")) or ".." in path.parts:
        raise RestoreHold("unsafe_transfer_path")
    if os.name == "nt" and (path.drive and not path.is_absolute() or
                            any(":" in part or part.endswith((".", " ")) for part in path.parts if part != path.anchor)):
        raise RestoreHold("unsafe_transfer_path")
    absolute = path.absolute()
    if os.name == "nt":
        import ctypes
        if ctypes.windll.kernel32.GetDriveTypeW(absolute.anchor) not in (2, 3):
            raise RestoreHold("local_volume_required")
    for parent in [*reversed(absolute.parents), absolute]:
        if parent.name.casefold() == ".axi" or parent.name.casefold().startswith("axi-copying-"):
            raise RestoreHold("unsafe_transfer_path")
        _directory(parent)
    return absolute.resolve(strict=True)



def _comparison_state(folder, evidence, authority, stage):
    """Inspect only a private, verified copy of the ledger. Never open a backup in SQLite."""
    from contextlib import closing
    tree = _verified_snapshot(folder, evidence, authority)
    files = dict(tree["files"])
    if _copy_checked(folder/"data"/"store.sqlite", stage) != files.pop("store.sqlite"):
        raise RestoreHold("snapshot_contents_changed")
    uri = stage.resolve().as_uri()+"?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        _verify_db(db, authority)
        lineage = _binding(db)[0]
        tasks = {}
        for key, spec, checksum in db.execute("SELECT id,spec,hash FROM tasks"):
            tasks[key] = hashlib.sha256(canonical([spec, checksum]).encode())
        for key, state, detail, at in db.execute("SELECT id,state,detail,at FROM receipts ORDER BY seq"):
            tasks[key].update(canonical([state, detail, at]).encode())
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        active = set(db.execute("SELECT node,version FROM active")) if "active" in tables else set()
        revoked = (set(db.execute("SELECT node,version FROM changes WHERE action='revoked'"))
                   if "changes" in tables else set())
    return lineage, {k: h.digest() for k, h in tasks.items()}, files, active, revoked


def _differences(left, right):
    return dict(left_only=len(left.keys()-right.keys()), right_only=len(right.keys()-left.keys()),
                changed=sum(left[key] != right[key] for key in left.keys() & right.keys()))


def snapshot_compare(left, right):
    """Describe two independently verified inventories without selecting a winner."""
    from tempfile import TemporaryDirectory
    refs = [(_transfer_folder(Path(folder)), evidence, authority)
            for folder, evidence, authority in (left, right)]
    with TemporaryDirectory(prefix="AXI-review-") as tmp:
        a, b = [_comparison_state(*ref, Path(tmp)/str(i)) for i, ref in enumerate(refs)]
        for ref in refs:
            _verified_snapshot(*ref)
    if a[0] != b[0]:
        raise RestoreHold("unrelated_workspaces")
    result = dict(tasks=_differences(a[1], b[1]), files=_differences(a[2], b[2]),
                  active_only=dict(left=len(a[3]-b[3]), right=len(b[3]-a[3])),
                  active_but_revoked_elsewhere=dict(left=len(a[3] & b[4]), right=len(b[3] & a[4])))
    if left[1] == right[1]:
        return dict(status="IDENTICAL", **result)
    return dict(status="HOLD", reason="different_snapshots", **result)


def snapshot_copy(folder, destination, evidence, authority):
    """Copy a verified snapshot into a new directory. Never reuse partial output."""
    import shutil
    source = _transfer_folder(folder)
    target = _transfer_folder(destination)
    if target.is_relative_to(source) or target.is_relative_to(Path(".axi").resolve()):
        raise RestoreHold("unsafe_transfer_path")
    for parent in (target, *target.parents):
        if (parent.name.casefold().startswith("axi-backup-") or
                (os.path.lexists(parent / "inventory.json") and os.path.lexists(parent / "data"))):
            raise RestoreHold("destination_inside_backup")
    expected = _verified_snapshot(source, evidence, authority)
    required = sum(row[0] for row in expected["files"].values()) + (source/"inventory.json").stat().st_size
    if shutil.disk_usage(target).free < required:
        raise RestoreHold("insufficient_space")
    suffix = uuid.uuid4().hex
    stage, final = target / ("AXI-copying-" + suffix), target / ("AXI-backup-" + suffix)
    if os.path.lexists(final):
        raise RestoreHold("destination_exists")
    stage.mkdir(mode=0o700)
    data = stage / "data"
    data.mkdir(mode=0o700)
    if _tree(source/"data", data) != expected:
        raise RestoreHold("transfer_contents_changed")
    if _copy_checked(source/"inventory.json", stage/"inventory.json")[1] != evidence:
        raise RestoreHold("snapshot_inventory_changed")
    snapshot_check(source, evidence, authority)
    _verified_snapshot(stage, evidence, authority)
    try:
        _publish_workspace(stage, final)
    except RestoreHold as exc:
        if str(exc) == "workspace_exists":
            raise RestoreHold("destination_exists") from exc
        raise
    snapshot_check(final, evidence, authority)
    return dict(status="COPIED", folder=final.name, files=len(expected["files"]), bytes=required)


def snapshot_check(folder, evidence, authority, *, restore=False):
    from contextlib import closing
    if folder.name.casefold().startswith("axi-copying-") or folder.resolve().name.casefold().startswith("axi-copying-"):
        raise RestoreHold("incomplete_transfer")
    tree = _verified_snapshot(folder, evidence, authority)
    data = folder / "data"
    if not restore:
        return dict(status="VERIFIED", files=len(tree["files"]), evidence=evidence)
    root = Path(".axi")
    if os.path.lexists(root):
        raise RestoreHold("workspace_exists")
    require(not Path.cwd().resolve().is_relative_to(folder.resolve()), "restore inside backup")
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(prefix="AXI-staging-", dir=".") as scratch:
        stage = Path(scratch) / "data"
        stage.mkdir(mode=0o700)
        require(_tree(data, stage) == tree and _tree(stage) == tree, "staging mismatch")
        path = stage / "store.sqlite"
        _file_info(path)
        require(all(not os.path.lexists(stage / (path.name + suffix))
                    for suffix in ("-wal", "-journal", "-shm")), "unexpected database sidecar")
        # A same-volume directory rename preserves the file ID. Prepare the final
        # binding before publication so a killed process cannot expose a moved DB.
        location = _location(path)
        with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=rw", uri=True)) as db:
            require(db.execute("PRAGMA user_version").fetchone() == (1,), "unsupported ledger")
            require(db.execute("PRAGMA journal_mode").fetchone() == ("delete",), "snapshot journal")
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                db.execute("BEGIN IMMEDIATE")
                binding = _binding(db)
                require(binding is not None, "missing binding")
                current = _bind_copy(db, binding, authority, location)
                result = dict(status="BOUND", authority=_authority(db, current), generation=current[2])
        with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
            _verify_db(db, result["authority"])
            require(_binding(db)[1] == _location(path) == location, "staged identity changed")
        expected = dict(dirs=tree["dirs"], files=dict(tree["files"]))
        expected["files"][path.name] = _copy_checked(path)
        require(_tree(stage) == expected, "staging changed")
        _publish_workspace(stage, root)
        return result


def _publish_workspace(stage, root):
    """Publish only to an absent destination, including in a race with mkdir."""
    import sys
    try:
        if os.name == "nt":
            stage.rename(root)
        elif sys.platform == "linux":
            import ctypes
            libc = ctypes.CDLL(None, use_errno=True)
            rename = getattr(libc, "renameat2", None)
            require(rename is not None, "exclusive directory rename unavailable")
            rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
            rename.restype = ctypes.c_int
            # AT_FDCWD and RENAME_NOREPLACE
            if rename(-100, os.fsencode(stage), -100, os.fsencode(root), 1):
                code = ctypes.get_errno()
                raise OSError(code, os.strerror(code))
        else:
            raise RestoreHold("exclusive_rename_unavailable")
    except FileExistsError as exc:
        raise RestoreHold("workspace_exists") from exc

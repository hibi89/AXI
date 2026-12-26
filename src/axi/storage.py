"""Operator-owned state. No external executable or user-provided workspace roots."""
import hashlib
import os
import sqlite3
import stat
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


@contextmanager
def _store():
    root = safe_dir(Path(".axi"))
    dbpath = root / "store.sqlite"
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
        db.close()


class RouteHold(PermissionError):
    """A local route was unavailable. Persist a reason without fabricating output."""


class RestoreHold(PermissionError):
    pass


def _location():
    path = Path(".axi/store.sqlite").resolve()
    info = path.stat()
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
            if not moved:
                raise RestoreHold("already_bound")
            if expected != _authority(db, binding):
                raise RestoreHold("authority_mismatch")
            require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
                    and not db.execute("PRAGMA foreign_key_check").fetchone(), "damaged ledger")
            db.execute("INSERT INTO workspace_bindings(lineage,location,approved) VALUES(?,?,?)",
                       (binding[0], _location(), expected))
            binding = _binding(db)
        return dict(status="BOUND" if expected is not None else "CURRENT",
                    authority=_authority(db, binding), generation=binding[2])


def record(db, run, state, detail):
    db.execute("INSERT INTO receipts(id,state,detail) VALUES(?,?,?)", (run, state, canonical(detail)))


def submit(spec):
    validate(spec)
    run = uuid.uuid4().hex
    with ledger() as db:
        db.execute("INSERT INTO tasks VALUES(?,?,?)", (run, canonical(spec), digest(spec)))
        record(db, run, "QUEUED", {"task_digest": digest(spec)})
    return run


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


def execute(run, solve, model=None, *, resume=False, lock=None, select_model=None):
    require(select_model is None or (model is None and not resume and lock is None),
            "automatic routing cannot override a pinned execution")
    # Keep one connection for this attempt. Each block still commits independently.
    # No transaction is held during solver or model calls.
    with exclusive(run), ledger() as db:
        return _claimed(db, run, solve, model, resume, lock, select_model)


def _claimed(db, run, solve, model, resume, lock, select_model):
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT spec,hash FROM tasks WHERE id=?", (run,)).fetchone()
        require(row and len(run) == 32 and all(x in "0123456789abcdef" for x in run), "unknown run")
        task = validate(parse(row[0]))
        require(digest(task) == row[1], "task changed")
        state = db.execute("SELECT state FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 1",
                           (run,)).fetchone()[0]
        pipeline = task["family"] == "backend.pipeline"
        if pipeline:
            queued = db.execute("SELECT detail FROM receipts WHERE id=? AND state='QUEUED' ORDER BY seq LIMIT 1",
                                (run,)).fetchone()
            require(queued and parse(queued[0]).get("task_digest") == row[1], "pipeline task changed")
            require(lock == ({"kind": "pipeline-resume.v1"} if resume else None), "pipeline mode")
            lock = {"kind": "pipeline-resume.v1", "task": row[1]}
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
        running = {"package": digest(lock) if lock else None}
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
        if select_model is not None:
            model = select_model(task["family"])
        if model is not None and task["input_refs"]:
            raise PermissionError("asset not approved for model input")
        with db:
            gate(db, run)
            prepared, asset_lock = materialize(db, task)
        before = time.perf_counter_ns()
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
            detail = dict(reason=str(exc) if isinstance(exc, (ModelError, RouteHold)) else type(exc).__name__,
                          usage=model.history if model else [])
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

"""AXI subset of the documented AXNODE envelope; inspect never invokes a payload."""
from contextlib import contextmanager
import hashlib
import re
import struct
import uuid

from .task import canonical, digest, parse, require

HEADER = struct.Struct("<8sHHIQQ32s")
ENTRY = struct.Struct("<16sBBHQQ32sH")
MAGIC = b"AXNODE1\0"
MAX_SIZE = 64 << 20
MAX_SECTOR = 10 << 20
VERSION = (0, 1)


def sha(data):
    return hashlib.sha256(data).digest()


def pack(sectors):
    require(1 <= len(sectors) <= 64, "count")
    payload = bytearray()
    index = bytearray()
    for name, kind, data in sectors:
        require(type(data) is bytes and 0 < len(data) <= MAX_SECTOR, "sector size")
        require(kind in (1, 2, 3) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,79}", name), "sector")
        key = uuid.uuid5(uuid.NAMESPACE_URL, "axi:sector:" + name).bytes
        index.extend(ENTRY.pack(key, kind, 0, 0, HEADER.size + len(payload), len(data),
                                sha(data), len(name)))
        index.extend(name.encode())
        payload.extend(data)
        require(len(payload) + len(index) + HEADER.size <= MAX_SIZE, "container size")
    result = HEADER.pack(MAGIC, *VERSION, len(sectors), HEADER.size + len(payload),
                         len(index), sha(index)) + payload + index
    Container(result).verify()
    return result


def _layout(header, total):
    require(HEADER.size <= total <= MAX_SIZE and len(header) == HEADER.size, "file size")
    magic, major, minor, count, offset, size, expected = HEADER.unpack(header)
    require(magic == MAGIC and (major, minor) == VERSION and 1 <= count <= 64, "header")
    require(HEADER.size <= offset and offset + size == total
            and count * ENTRY.size <= size <= count * (ENTRY.size + 80), "index bounds")
    return count, offset, size, expected


def _entries(index, layout, *, inspection):
    count, offset, size, expected = layout
    require(len(index) == size and sha(index) == expected, "index hash")
    entries = {}
    ids = set()
    spans = []
    # Only read-only views accept composed Hangul syllables. Both alphabets
    # are NFC-stable, with no combining marks or decomposed jamo allowed.
    pattern = (r"[A-Za-z가-힣][A-Za-z가-힣0-9_-]*" if inspection
               else r"[A-Za-z][A-Za-z0-9_-]*")
    pos = 0
    for _ in range(count):
        require(pos + ENTRY.size <= size, "entry truncated")
        uid, kind, flags, reserved, start, length, checksum, width = ENTRY.unpack_from(index, pos)
        pos += ENTRY.size
        require(1 <= width <= 80 and pos + width <= size, "name bounds")
        name = index[pos:pos + width].decode("utf8")
        pos += width
        require(re.fullmatch(pattern, name)
                and name not in entries and uid not in ids, "name or id")
        require(kind in (1, 2, 3) and not flags and not reserved, "unsupported flags")
        require(HEADER.size <= start and 0 < length <= MAX_SECTOR and start + length <= offset,
                "payload bounds")
        ids.add(uid)
        spans.append((start, start + length))
        entries[name] = dict(kind=kind, offset=start, size=length, sha256=checksum.hex())
    require(pos == size and sum(e["kind"] == 1 for e in entries.values()) == 1, "control")
    cursor = HEADER.size
    for start, end in sorted(spans):
        require(start == cursor, "gap or overlap")
        cursor = end
    require(cursor == offset, "unindexed bytes")
    return entries


class Container:
    def __init__(self, data, *, inspection=False):
        require(type(data) is bytes, "file size")
        layout = _layout(data[:HEADER.size], len(data))
        self.entries = _entries(data[layout[1]:], layout, inspection=inspection)
        self.data = data
        self.loaded = []

    def load(self, name, kind):
        entry = self.entries.get(name)
        require(entry and entry["kind"] == kind, "sector type")
        start = entry["offset"]
        raw = self.data[start:start + entry["size"]]
        require(sha(raw).hex() == entry["sha256"], "payload hash")
        self.loaded.append(name)
        return raw

    def verify(self):
        for name, entry in self.entries.items():
            self.load(name, entry["kind"])
        return sha(self.data).hex()


def export(body):
    # AXI-specific routing metadata is external. No new binary opcode numbers.
    if body["family"] == "backend.transform":
        control = {"profile": "axi-transform-v1", "entry": "expression"}
        data = pack([("control", 1, canonical(control).encode()),
                     ("expression", 3, canonical(body["plan"]).encode())])
        return data, dict(node=body["node"], version=body["version"], source_sha256=digest(body),
                          binary_sha256=sha(data).hex(), effect="pure", evaluator=body["evaluator"])
    control = {"profile": "axi-settlement-v1", "entry": "settle", "resource": "rules"}
    from .graph import graph
    control["graph"] = graph(body.get("strategy", "split.v1"))
    data = pack([("control", 1, canonical(control).encode()),
                 ("rules", 3, canonical(body["plan"]).encode())])
    sidecar = {"node": body["node"], "version": body["version"],
               "source_sha256": sha(canonical(body).encode()).hex(),
               "binary_sha256": sha(data).hex(), "effect": "pure",
               "identity": body["identity"], "evaluator": body["evaluator"]}
    return data, sidecar


def resolve(data, metadata, approved):
    # External files cannot grant trust. Rebuild both bindings from an active local version.
    expected_data, expected_meta = export(approved)
    require(sha(data) == sha(expected_data) and canonical(metadata) == canonical(expected_meta),
            "untrusted package")
    container = Container(data)
    control = parse(container.load("control", 1))
    if approved["family"] == "backend.transform":
        require(control["profile"] == "axi-transform-v1", "unsupported profile")
        return parse(container.load(control["entry"], 3)), control
    require(control["profile"] == "axi-settlement-v1", "unsupported profile")
    return parse(container.load(control["resource"], 3)), control


@contextmanager
def _checked_reader(path, minimum, maximum):
    """Check the file identity and extent around a single open handle."""
    import os
    import stat

    before = path.lstat()

    def check(info):
        require(stat.S_ISREG(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 1024
                and minimum <= info.st_size <= maximum and os.path.samestat(before, info)
                and (before.st_size, before.st_mtime_ns) == (info.st_size, info.st_mtime_ns),
                "invalid or changed package")

    check(before)
    with path.open("rb", buffering=0) as source:
        check(os.fstat(source.fileno()))
        yield source, before.st_size
        check(os.fstat(source.fileno()))
        check(path.lstat())


def bounded(path, limit):
    with _checked_reader(path, 0, limit) as (source, size):
        return _read_exact(source, size)


def write_package(name, expected_version=None):
    from pathlib import Path
    from .registry import search
    from .storage import safe_dir, publish

    matches = [v for v in search(name) if v["node"] == name and v["status"] == "promoted"]
    require(len(matches) == 1, "no promoted version")
    body = matches[0]
    require(expected_version is None or body["version"] == expected_version, "active version changed")
    del body["status"], body["sha256"]
    data, meta = export(body)
    root = safe_dir(safe_dir(Path(".axi")) / "experiences")
    folder = root / uuid.uuid4().hex
    folder.mkdir(mode=0o700)
    filename = "backend.axnode"
    publish(folder, filename, data)
    publish(folder, filename + ".axi.json", canonical(meta).encode())
    return {"file": str(folder / filename), "metadata": meta}


def _approval_history(db, body):
    """Check the validation and activation trail without running the plan."""
    phase = previous = None
    for seq, action, raw in db.execute(
            "SELECT seq,action,evidence FROM changes WHERE node=? AND version=? ORDER BY seq",
            (body["node"], body["version"])):
        evidence = parse(raw)
        require(type(evidence) is dict and evidence, "missing evidence")
        if phase is None and action == "draft":
            require("trace" in evidence or evidence.get("action") == "repair", "draft")
        elif phase == "draft" and action == "validated":
            if body["family"] == "backend.settlement":
                checks = evidence.get("checks")
                require(evidence.get("checker") == "settlement-exact.v1" and type(checks) is list
                        and len(checks) == 5 and all(c is True for c in checks), "settlement checks")
            else:
                _transform_evidence(body, evidence)
        elif phase in ("validated", "retired") and action == "promoted":
            require(evidence.get("authority") == "local-operator" and
                    evidence.get("action") == ("promote" if phase == "validated" else "rollback") and
                    re.fullmatch("[0-9a-f]{64}", evidence.get("reason_digest", "")), "promotion")
        elif phase == "promoted" and action == "promoted":
            require(body["family"] == "backend.transform" and evidence.get("action") == "revalidate"
                    and evidence.get("previous_activation") == previous and evidence.get("original_n", 0) > 0
                    and evidence["original_n"] == evidence.get("original_passed"), "revalidation")
            _transform_evidence(body, evidence)
        elif phase == "promoted" and action == "retired":
            require(type(evidence.get("replacement")) is int, "replacement")
        else:
            raise ValueError("approval sequence")
        phase, previous = action, seq
    require(phase == "promoted", "inactive")
    return previous


def _transform_evidence(body, evidence):
    require(evidence.get("checker") == body["evaluator"] == "transform-exact.v1"
            and evidence.get("version_digest") == digest(body) and evidence.get("n", 0) > 0
            and evidence["n"] == evidence.get("passed") and evidence.get("errors") == [], "transform checks")


def preflight(path, *, include_binding=False):
    """Inspect the file pair against a read-only view of current local approvals."""
    import os
    import sqlite3
    from contextlib import closing
    from pathlib import Path
    from .registry import read, state
    from .storage import check_workspace, _directory, _file_info, RestoreHold
    result = dict(status="HOLD", envelope="NOT_RUN", metadata="NOT_RUN",
                  approval="NOT_RUN", execution="NOT_RUN", model_calls=0)
    if str(path).startswith(("//", "\\\\")):
        return dict(result, reason="local_path_required")
    try:
        for parent in path.absolute().parents:
            _directory(parent)
        data = bounded(path, MAX_SIZE)
        checksum = Container(data).verify()
        result.update(envelope="PASS", envelope_sha256=checksum)
    except (ValueError, OSError, struct.error, OverflowError):
        return dict(result, envelope="FAIL", reason="invalid_envelope")
    try:
        meta = parse(bounded(path.with_name(path.name + ".axi.json"), 65536))
        node, version = meta["node"], meta["version"]
        require(isinstance(node, str) and 0 < len(node) <= 256 and node.isascii()
                and type(version) is int and 0 < version < 2**63, "invalid version")
        if meta.get("binary_sha256") != checksum:
            return dict(result, reason="envelope_mismatch")
        result["metadata"] = "PAIRED"
    except FileNotFoundError:
        return dict(result, reason="missing_metadata")
    except (KeyError, TypeError, ValueError, OSError, RecursionError):
        return dict(result, reason="invalid_metadata")
    root = Path(".axi")
    ledger = root/"store.sqlite"
    try:
        _directory(root)
        _file_info(ledger)
        for suffix in ("-shm", "-wal", "-journal"):
            item = root/(ledger.name+suffix)
            if os.path.lexists(item):
                _file_info(item)
        with closing(sqlite3.connect(ledger.resolve().as_uri()+"?mode=ro", uri=True, timeout=2)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("BEGIN")
            check_workspace(db)
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='versions'").fetchone():
                return dict(result, reason="missing_registry")
            if not db.execute("SELECT 1 FROM versions WHERE node=? AND version=?", (node, version)).fetchone():
                return dict(result, reason="missing_version")
            active = db.execute("SELECT version FROM active WHERE node=?", (node,)).fetchone()
            if state(db, node, version) != "promoted" or active != (version,):
                return dict(result, approval="INACTIVE", reason="inactive_version")
            body = read(db, node, version)
            epoch = _approval_history(db, body)
            require(body["node"] == node and body["version"] == version and
                    body["family"] in ("backend.transform", "backend.settlement"), "version identity")
    except FileNotFoundError:
        return dict(result, reason="missing_workspace")
    except RestoreHold as exc:
        return dict(result, reason=str(exc))
    except (OSError, sqlite3.Error, TypeError, ValueError, KeyError, RecursionError):
        return dict(result, reason="approval_unavailable")
    try:
        _, control = resolve(data, meta, body)
    except (TypeError, ValueError, KeyError, RecursionError, struct.error, OverflowError):
        return dict(result, reason="package_mismatch")
    if include_binding:
        result.update(node=node, body_digest=digest(body), activation=epoch,
                      identity=body.get("identity"), family=body["family"])
    return dict(result, status="MATCH", approval="ACTIVE", version=version, profile=control["profile"])


def _single_lookup(task, db):
    from .registry import _route
    from .storage import check_workspace
    from .transform import _lookup
    require(not db.in_transaction, "unexpected transaction")
    with db:
        db.execute("BEGIN")
        check_workspace(db)
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='active'").fetchone():
            return None
        body = _lookup(db, task, False) if task["family"] == "backend.transform" else _route(db, task)
        if body is not None:
            if db.execute("SELECT version FROM active WHERE node=?", (body["node"],)).fetchone() != (body["version"],):
                raise PermissionError("inactive package")
            return body, _approval_history(db, body)
        return None


_lookup_package = _single_lookup


def _read_exact(source, amount):
    data = source.read(amount)
    require(len(data) == amount, "short package read")
    return data


def _stream_verify(source, header, index, entries):
    # The physical order may differ from the order of the index entries.
    full = hashlib.sha256(header)
    source.seek(HEADER.size)
    for item in sorted(entries.values(), key=lambda entry: entry["offset"]):
        sector = hashlib.sha256()
        left = item["size"]
        while left:
            block = _read_exact(source, min(left, 256 * 1024))
            sector.update(block)
            full.update(block)
            left -= len(block)
        require(sector.hexdigest() == item["sha256"], "payload hash")
    full.update(index)
    return full.hexdigest()


def inspect_file(path, *, verify=False):
    """Read only the envelope directory unless full verification was requested."""
    with _checked_reader(path, HEADER.size, MAX_SIZE) as (source, size):
        header = _read_exact(source, HEADER.size)
        layout = _layout(header, size)
        source.seek(layout[1])
        index = _read_exact(source, layout[2])
        entries = _entries(index, layout, inspection=True)
        if verify:
            result = dict(envelope_sha256=_stream_verify(source, header, index, entries), trust="UNASSESSED")
        else:
            result = dict(entries=entries, payloads_verified=False)
    return result


def _read_run_pair(path):
    from .storage import PackageInvalid
    try:
        data = bounded(path, MAX_SIZE)
        checksum = Container(data).verify()
    except (ValueError, struct.error, OverflowError) as exc:
        raise PackageInvalid("invalid_envelope") from exc
    try:
        meta = parse(bounded(path.with_name(path.name + ".axi.json"), 65536))
        require(type(meta) is dict and type(meta.get("node")) is str
                and 0 < len(meta["node"]) <= 256 and meta["node"].isascii()
                and type(meta.get("version")) is int and 0 < meta["version"] < 2**63,
                "metadata fields")
    except (ValueError, RecursionError, OverflowError) as exc:
        raise PackageInvalid("invalid_metadata") from exc
    if meta.get("binary_sha256") != checksum:
        raise PackageInvalid("envelope_mismatch")
    return data, meta


def _check_run_scope(db, task, data, meta):
    """Authenticate the selected pair before interpreting its applicability."""
    from .registry import read, state, source_mismatch
    from .storage import PackageHold, PackageInvalid
    key = meta["node"], meta["version"]
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='versions'").fetchone():
        raise PackageHold("missing_registry")
    if not db.execute("SELECT 1 FROM versions WHERE node=? AND version=?", key).fetchone():
        raise PackageHold("missing_version")
    body = read(db, *key)
    expected, metadata = export(body)
    if data != expected or canonical(meta) != canonical(metadata):
        raise PackageInvalid("package_mismatch")
    active = db.execute("SELECT version FROM active WHERE node=?", key[:1]).fetchone()
    if active and active != key[1:]:
        from .storage import ReplacedPackage
        raise ReplacedPackage("version_replaced")
    if state(db, *key) != "promoted" or not active:
        raise PackageHold("inactive_version")
    if task["family"] != body["family"]:
        raise PackageHold("family_changed")
    mismatch = source_mismatch(db, body, task)
    if mismatch:
        raise PackageHold(mismatch)
    if task["family"] == "backend.settlement" and task["case"]["identity"] != body["identity"]:
        raise PackageHold("settlement_identity_mismatch")
    if task["family"] == "backend.transform":
        from .transform import contract
        if contract(task)[0] != body["node"]:
            raise PackageHold("contract_changed")


def preview_binding(task, key, version, checksum, activation):
    """Change detector only. The registry still determines authority."""
    return digest(dict(schema="axi.binding.v1", task=digest(task), node=key,
                       version=version, body=checksum, activation=activation))


def operate(args):
    from .backend import check_contract
    from .graph import run_graph
    from .storage import execute_package, PackageHold

    if args.op == "export":
        return write_package(args.name)
    if args.op == "preflight":
        return preflight(args.file)
    if args.op in ("inspect", "validate"):
        return inspect_file(args.file, verify=args.op == "validate")
    require(args.op == "run", "operation")
    require(not (getattr(args, "resume", False) and getattr(args, "expect_preview", None)
                 is not None), "resume uses the original activation")
    from .storage import PackageInvalid
    issue = None
    try:
        data, meta = _read_run_pair(args.file)
    except PackageInvalid as exc:
        from pathlib import Path
        if getattr(args, "resume", False) or not Path(".axi/store.sqlite").is_file():
            raise
        issue = exc
        data, meta = None, None

    def check(db, task):
        if issue is not None:
            raise issue
        _check_run_scope(db, task, data, meta)
        expected = getattr(args, "expect_preview", None)
        if expected is not None:
            from .registry import read
            body = read(db, meta["node"], meta["version"])
            current = preview_binding(task, meta["node"], meta["version"],
                                      digest(body), _approval_history(db, body))
            if current != expected:
                raise PackageHold("preview_changed")

    def solve(task, db, epoch):
        def current_body(message):
            selected = _lookup_package(task, db)
            if selected is None:
                raise PermissionError(message)
            body, active = selected
            plan, control = resolve(data, meta, body)
            if epoch is None:
                raise PackageHold("node_activation_unknown")
            if active != epoch:
                raise PackageHold("node_activation_changed")
            return body, plan, control

        if task["family"] == "backend.transform":
            from .transform import run
            approved, plan, _ = current_body("unapproved transform")
            require(plan == approved["plan"], "program mismatch")
            value, metrics = run(task, approved=approved)
            metrics.update(lock=meta, activation=epoch)
            return value, metrics
        check_contract(task)
        _, plan, control = current_body("missing active local experience")
        value, steps = run_graph(args.run_id, task, plan, control, dict(meta, activation=epoch))
        return value, {"route": "AXNODE", "model_calls": 0, "plan": plan,
                       "decision": value["status"], "lock": meta, "activation": epoch, "steps": steps}
    return execute_package(args.run_id, solve, resume=getattr(args, "resume", False), lock=meta, precheck=check)

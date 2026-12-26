"""Bounded, pure settlement graph. Only validated operators can be scheduled."""
from contextlib import contextmanager

from .backend import KEYS
from .storage import ledger, gate
from .task import canonical, digest, parse, require

TYPES = {"SELECT": ((), "key"), "FILTER": (("key",), "amounts"),
         "TOTAL": (("amounts",), "total"), "COUNT": (("amounts",), "count"),
         "JOIN": (("total", "count"), "result"),
         "REDUCE": (("amounts",), "result")}


def graph(strategy="split.v1"):
    require(strategy in ("split.v1", "compact.v2"), "unsupported procedure")
    nodes = [
        ["key", "SELECT", [], None],
        ["single", "FILTER", ["key"], "receipt"],
        ["compound", "FILTER", ["key"], "vendor_receipt"],
        ["total", "TOTAL", ["single", "compound"], None],
        ["count", "COUNT", ["single", "compound"], None],
        ["finish", "JOIN", ["total", "count"], None],
    ]
    if strategy == "compact.v2":
        return nodes[:3] + [["finish", "REDUCE", ["single", "compound"], None]]
    return nodes


def evaluate(case, plan, strategy):
    values = {}
    for name, op, parents in schedule(graph(strategy), case["identity"]):
        values[name] = operate(op, [values[p] for p in parents], case, plan)
    return values["finish"]


def schedule(nodes, identity):
    require(identity in KEYS and type(nodes) is list and 1 <= len(nodes) <= 32, "graph size")
    pending = {}
    for node in nodes:
        require(type(node) is list and len(node) == 4, "node format")
        name, op, parents, condition = node
        require(type(name) is str and name.isidentifier() and name not in pending
                and type(op) is str and op in TYPES and type(parents) is list
                and all(type(p) is str for p in parents) and len(set(parents)) == len(parents)
                and condition in (None, *KEYS), "node fields")
        pending[name] = node
    used = {p for node in nodes for p in node[2]}
    require(set(pending) - used == {"finish"} and pending["finish"][1] in ("JOIN", "REDUCE"), "graph sink")
    order = []
    seen = set()
    selected = {}
    while pending:
        ready = [n for n, (_, _, parents, _) in pending.items() if set(parents) <= seen]
        require(ready, "cycle or dangling input")
        for n in ready:
            name, op, parents, condition = pending.pop(n)
            seen.add(name)
            if condition is not None and condition != identity:
                continue
            deps = [k for k in parents if k in selected]
            inputs, output = TYPES[op]
            require(tuple(selected[k] for k in deps) == inputs, "type or join mismatch")
            selected[name] = output
            order.append((name, op, deps))
    require("finish" in selected, "missing join")
    return order


def operate(op, args, case, plan):
    if op == "SELECT":
        require(plan == {"key": KEYS[case["identity"]], "duplicate": "once", "conflict": "hold"},
                "plan mismatch")
        return plan["key"]
    if op == "FILTER":
        amounts = {}
        for row in case["rows"]:
            key = tuple(row[k] for k in args[0])
            if amounts.setdefault(key, row["cents"]) != row["cents"]:
                return None
        return list(amounts.values())
    if op == "REDUCE":
        if args[0] is None:
            return dict(status="HOLD", total_cents=None, count=None)
        return dict(status="OK", total_cents=sum(args[0]), count=len(args[0]))
    if op == "TOTAL":
        return None if args[0] is None else sum(args[0])
    if op == "COUNT":
        return None if args[0] is None else len(args[0])
    require(op == "JOIN" and (args[0] is None) == (args[1] is None), "incomplete join")
    return dict(status="HOLD" if args[0] is None else "OK", total_cents=args[0], count=args[1])


def dependency_key(op, args, case, plan, context):
    """Scope each pure operation to its direct inputs, never cache a write."""
    if op == "SELECT":
        used = [case["identity"], plan]
    elif op == "FILTER":
        used = [args, case["conflict"], case["rows"]]
    elif op == "COUNT":
        used = None if args[0] is None else len(args[0])
    else:
        used = args
    return digest([context, op, used])


def run_graph(run, task, plan, control, lock):
    nodes = control["graph"]
    case = task["case"]
    for identity in KEYS:
        schedule(nodes, identity)
    order = schedule(nodes, case["identity"])
    signature = digest([task, plan, control, lock, "synthetic-v1", "graph.v1"])
    scope = digest(["graph.v1", "synthetic-v1", lock, task["evaluator_version"],
                    task["environment_fingerprint"], task["approved_capabilities"], task["constraints"]])
    with ledger() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS graph_locks(
            run TEXT PRIMARY KEY REFERENCES tasks(id), signature TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS checkpoints(
            run TEXT REFERENCES graph_locks, name TEXT, value TEXT NOT NULL, hash TEXT NOT NULL,
            PRIMARY KEY(run,name))""")
        db.execute("""CREATE TABLE IF NOT EXISTS dependency_keys(
            run TEXT, name TEXT, cache_key TEXT NOT NULL, binding TEXT NOT NULL, PRIMARY KEY(run,name),
            FOREIGN KEY(run,name) REFERENCES checkpoints(run,name))""")
        db.execute("CREATE INDEX IF NOT EXISTS graph_signature ON graph_locks(signature)")
        db.execute("CREATE INDEX IF NOT EXISTS deps_lookup ON dependency_keys(cache_key)")
        db.execute("CREATE INDEX IF NOT EXISTS receipt_by_run ON receipts(id, state)")
        db.execute("INSERT OR IGNORE INTO graph_locks VALUES(?,?)", (run, signature))
        stored = db.execute("SELECT signature FROM graph_locks WHERE run=?", (run,)).fetchone()
        require(stored == (signature,), "checkpoint dependencies changed")
        db.commit()
        hit = _reuse_complete(db, run, case, plan, scope, signature, order)
        if hit is not None:
            return hit
        return _walk(db, run, case, plan, scope, signature, order)


@contextmanager
def checkpoint(connection):
    # Reuse one connection but preserve durable commits after each completed step.
    with connection:
        yield connection


def _walk(connection, run, case, plan, scope, signature, order):
    values = {}
    trace = []
    for name, op, deps in order:
        args = [values[k] for k in deps]
        key = dependency_key(op, args, case, plan, scope)
        reused = None
        with checkpoint(connection) as db:
            gate(db, run)
            row = db.execute("SELECT value,hash FROM checkpoints WHERE run=? AND name=?",
                             (run, name)).fetchone()
            if row:
                value = parse(row[0])
                require(digest([signature, name, value]) == row[1], "checkpoint corruption")
            else:
                cached = db.execute("""
                    SELECT c.run,c.value,c.hash,g.signature,d.binding
                    FROM dependency_keys d JOIN checkpoints c USING(run,name)
                    JOIN graph_locks g USING(run)
                    WHERE d.cache_key=? AND d.name=? AND d.run<>?
                      AND EXISTS (SELECT 1 FROM receipts WHERE id=d.run AND state='COMPLETED')
                    ORDER BY d.rowid DESC LIMIT 1""", (key, name, run)).fetchone()
                if cached:
                    reused, raw, expected, previous, binding = cached
                    require(binding == digest([reused, key, expected]), "checkpoint key corruption")
                    value = parse(raw)
                    require(digest([previous, name, value]) == expected, "corrupt previous checkpoint")
                else:
                    value = operate(op, args, case, plan)
                raw = canonical(value)
                require(len(raw) <= 65536, "checkpoint quota")
                db.execute("INSERT INTO checkpoints VALUES(?,?,?,?)",
                           (run, name, raw, digest([signature, name, value])))
                db.execute("INSERT INTO dependency_keys VALUES(?,?,?,?)",
                           (run, name, key, digest([run, key, digest([signature, name, value])])))
        values[name] = value
        trace.append({"name": name, "restored": bool(row), "reused_run": reused})
    return values["finish"], trace


def _reuse_complete(connection, run, case, plan, scope, signature, order):
    """Copy an exact completed graph atomically. Never batch newly computed work."""
    with checkpoint(connection) as db:
        gate(db, run)
        if db.execute("SELECT 1 FROM checkpoints WHERE run=? LIMIT 1", (run,)).fetchone():
            return None
        prior = db.execute("""
            SELECT g.run FROM graph_locks g
            WHERE g.signature=? AND g.run<>? AND EXISTS (
                SELECT 1 FROM receipts r WHERE r.id=g.run AND r.state='COMPLETED')
            ORDER BY g.rowid DESC LIMIT 1""", (signature, run)).fetchone()
        if not prior:
            return None
        previous = prior[0]
        saved = {name: (raw, checksum, key, binding) for name, raw, checksum, key, binding in
                 db.execute("""SELECT c.name,c.value,c.hash,d.cache_key,d.binding
                               FROM checkpoints c LEFT JOIN dependency_keys d USING(run,name)
                               WHERE c.run=?""", (previous,))}
        if set(saved) != {name for name, _, _ in order}:
            return None
        values, trace, records, keys = {}, [], [], []
        for name, op, parents in order:
            raw, checksum, key, binding = saved[name]
            require(len(raw) <= 65536, "checkpoint quota")
            value = parse(raw)
            require(digest([signature, name, value]) == checksum, "corrupt previous checkpoint")
            expected = dependency_key(op, [values[p] for p in parents], case, plan, scope)
            require(key == expected and binding == digest([previous, key, checksum]),
                    "checkpoint key corruption")
            values[name] = value
            records.append((run, name, raw, checksum))
            keys.append((run, name, key, digest([run, key, checksum])))
            trace.append(dict(name=name, restored=False, reused_run=previous, atomic_copy=True))
        db.executemany("INSERT INTO checkpoints VALUES(?,?,?,?)", records)
        db.executemany("INSERT INTO dependency_keys VALUES(?,?,?,?)", keys)
        return values["finish"], trace


def pipeline_order(task):
    """Validate all edges and compute a deterministic order from the single sink."""
    import re
    from .task import fields
    from .expression import check
    case = task["case"]
    fields(case, "inputs steps")
    require(not task["input_refs"] and task["evaluator_version"] == "pipeline.v1"
            and all(r["acceptance_ref"] == "pipeline.v1" for r in task["requirements"]),
            "pipeline contract")
    inputs, steps = case["inputs"], case["steps"]
    def name(s):
        return type(s) is str and re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,47}", s)
    require(type(inputs) is dict and all(name(k) for k in inputs) and type(steps) is dict
            and 1 <= len(steps) <= min(32, task["constraints"]["budget"])
            and all(name(k) for k in steps) and "finish" in steps, "pipeline size")
    check(inputs)
    pending, order, used = set(), [], set()

    def visit(key):
        require(key in steps and key not in pending, "cycle or missing step")
        if key in order:
            return
        pending.add(key)
        step = steps[key]
        fields(step, "node version sha256 args")
        require(type(step["node"]) is str and re.fullmatch(r"transform\.[0-9a-f]{64}", step["node"])
                and type(step["version"]) is int and 1 <= step["version"] < 2**63
                and type(step["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", step["sha256"])
                and type(step["args"]) is dict and 1 <= len(step["args"]) <= 32
                and all(name(k) for k in step["args"]), "step signature")
        for arg in sorted(step["args"]):
            edge = step["args"][arg]
            require(type(edge) is str, "edge type")
            kind, _, target = edge.partition(".")
            require(kind in ("input", "step") and name(target), "edge")
            if kind == "input":
                require(target in inputs, "missing input")
                used.add(target)
            else:
                visit(target)
        pending.remove(key)
        order.append(key)

    visit("finish")
    require(set(order) == set(steps) and used == set(inputs), "unreachable graph data")
    return order


def pipeline_bind(db, task, name):
    from .registry import read
    from .storage import RouteHold
    from .transform import activation, POLICY, EVALUATOR
    spec = task["case"]["steps"][name]
    try:
        body = read(db, spec["node"], spec["version"])
        binding = body["binding"]
        require(body["family"] == "backend.transform" and body["effect"] == "pure"
                and digest(body) == spec["sha256"] and body["node"] == spec["node"]
                and body["version"] == spec["version"] and binding["policy"] == POLICY
                and binding["evaluator"] == EVALUATOR and binding["environment"] == task["environment_fingerprint"]
                and binding["capabilities"] == task["approved_capabilities"]
                and set(binding["schema"]) == set(spec["args"]), "step binding")
        return body, activation(db, body)
    except (KeyError, ValueError, PermissionError) as exc:
        raise RouteHold("pipeline_dependency_unavailable") from exc


def _pipeline_progress(db, run, task, order, bindings):
    from .storage import RouteHold
    db.execute("""CREATE TABLE IF NOT EXISTS pipeline_progress(
        run TEXT REFERENCES tasks(id), position INTEGER, name TEXT, signature TEXT,
        value TEXT, origin TEXT, checksum TEXT, PRIMARY KEY(run,position))""")
    seal = digest(["pipeline-progress.v1", run, task, [bindings[k][1] for k in order]])
    rows = db.execute("""SELECT position,name,signature,value,origin,checksum FROM pipeline_progress
                         WHERE run=? ORDER BY position LIMIT 34""", (run,)).fetchall()
    if not rows:
        db.execute("INSERT INTO pipeline_progress VALUES(?,-1,'',?,'',NULL,?)",
                   (run, seal, digest([run, seal])))
        return seal, {}
    if rows[0] != (-1, "", seal, "", None, digest([run, seal])):
        raise RouteHold("pipeline_checkpoint_scope_changed")
    require(len(rows) <= len(order)+1, "extra checkpoints")
    restored = {}
    for index, (pos, key, sig, raw, origin, checksum) in enumerate(rows[1:]):
        require(pos == index and key == order[index] and type(raw) is str and len(raw) <= 32768
                and checksum == digest([seal, pos, key, sig, raw, origin]), "corrupt pipeline checkpoint")
        restored[key] = (sig, raw, origin)
    return seal, restored


def _save_stage(db, run, seal, index, key, signature, value, origin):
    raw = canonical(value)
    require(len(raw) <= 32768, "pipeline value quota")
    with db:
        gate(db, run)
        db.execute("INSERT INTO pipeline_progress VALUES(?,?,?,?,?,?,?)",
                   (run, index, key, signature, raw, origin,
                    digest([seal, index, key, signature, raw, origin])))


def resume_pipeline(run):
    from .storage import execute
    return execute(run, lambda task: run_pipeline(task, run), resume=True,
                   lock={"kind": "pipeline-resume.v1"})


def run_pipeline(task, run):
    from .expression import Program, check
    from .registry import registry
    from .storage import RouteHold
    from .transform import compatible, check_induced_scope
    from .backend40 import ERRORS
    order = pipeline_order(task)
    if not run or "scratch-write" not in task["approved_capabilities"]:
        raise RouteHold("missing_write_grant")
    case = task["case"]
    scope = digest({k: v for k, v in task.items() if k != "case"})
    values, lineage, trace = {}, {}, []
    with registry() as db:
        bindings = {key: pipeline_bind(db, task, key) for key in order}
        db.execute("""CREATE TABLE IF NOT EXISTS pipeline_values(
            run TEXT REFERENCES tasks(id), name TEXT, signature TEXT, value TEXT,
            PRIMARY KEY(run,name))""")
        db.execute("CREATE INDEX IF NOT EXISTS pipeline_lookup ON pipeline_values(signature)")
        db.execute("CREATE INDEX IF NOT EXISTS receipt_by_run ON receipts(id,state)")
        seal, saved = _pipeline_progress(db, run, task, order, bindings)
        db.commit()
        for key in order:
            spec = case["steps"][key]
            body, seq = bindings[key]
            args, parents = {}, {}
            for param, edge in spec["args"].items():
                kind, target = edge.split(".")
                if kind == "step":
                    args[param] = values[target]
                    parents[param] = lineage[target]
                else:
                    args[param] = case["inputs"][target]
            if not compatible(body["binding"]["schema"], args):
                raise RouteHold("pipeline_type_mismatch")
            check(args)
            check_induced_scope(body, args)
            lineage[key] = digest([spec, seq, parents])
            signature = digest(["pipeline.v1", scope, key, lineage[key], args])
            with db:
                gate(db, run)
                if pipeline_bind(db, task, key)[1] != seq:
                    raise RouteHold("approval_changed")
                row = None if key in saved else db.execute("""
                    SELECT v.run,v.value,r.detail FROM pipeline_values v
                    JOIN receipts r ON r.id=v.run AND r.state='EVALUATING'
                    WHERE v.signature=? AND v.name=? AND EXISTS (
                        SELECT 1 FROM receipts c WHERE c.id=v.run AND c.state='COMPLETED')
                    ORDER BY v.rowid DESC LIMIT 1""", (signature, key)).fetchone()
            origin = row[0] if row else None
            if key in saved:
                expected, raw, origin = saved[key]
                require(expected == signature, "checkpoint input changed")
                value = check(parse(raw))
            elif row:
                value = load_value(db, row[1])
                prior = parse(row[2])
                require(prior["route"] == "PIPELINE" and any(
                    s["name"] == key and s["signature"] == signature and s["output"] == digest(value)
                    for s in prior["steps"]), "pipeline cache mismatch")
            else:
                try:
                    value = Program(body["plan"]["expression"]).run(args)
                except ERRORS as exc:
                    raise RouteHold("pipeline_step_failed") from exc
            if key not in saved:
                _save_stage(db, run, seal, len(trace), key, signature, value, origin)
            values[key] = value
            trace.append(dict(name=key, node=spec["node"], version=spec["version"], digest=spec["sha256"],
                              activation=seq, signature=signature, output=digest(value),
                              reused_run=origin, restored=key in saved))
    return {"value": values["finish"]}, dict(route="PIPELINE", model_calls=0, usage=[],
                                              steps=trace, _pipeline_values=values)


# Canonical JSON never starts with '@'. Older inline records remain readable.
POOL_PREFIX = "@sha256:"


def encode_payload(raw):
    import zlib
    encoded = zlib.compress(raw.encode("ascii"), 1)
    return encoded if len(encoded) + 128 < len(raw) else raw


def decode_payload(payload):
    import zlib
    require(type(payload) in (bytes, str) and len(payload) <= 32768, "invalid pipeline payload")
    if type(payload) is str:
        return payload
    try:
        decoder = zlib.decompressobj()
        raw = decoder.decompress(payload, 32769)
        require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
                and len(raw) <= 32768, "invalid compressed pipeline payload")
        return raw.decode("ascii")
    except zlib.error as exc:
        raise ValueError("damaged compressed pipeline payload") from exc


def store_value(db, value):
    raw = canonical(value)
    if len(raw) < 1024:
        return raw
    checksum = digest(value)
    db.execute("""CREATE TABLE IF NOT EXISTS pipeline_pool(
        checksum TEXT PRIMARY KEY, payload BLOB NOT NULL)""")
    row = db.execute("SELECT payload FROM pipeline_pool WHERE checksum=?", (checksum,)).fetchone()
    if row:
        require(decode_payload(row[0]) == raw, "pipeline payload conflict")
    else:
        db.execute("INSERT INTO pipeline_pool VALUES(?,?)", (checksum, encode_payload(raw)))
    return POOL_PREFIX + checksum


def load_value(db, raw):
    from .expression import check
    require(type(raw) is str and len(raw) <= 32768, "invalid intermediate")
    if not raw.startswith(POOL_PREFIX):
        return check(parse(raw))
    key = raw[len(POOL_PREFIX):]
    require(len(key) == 64 and db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='pipeline_pool'").fetchone(),
            "missing pipeline pool")
    row = db.execute("SELECT payload FROM pipeline_pool WHERE checksum=?", (key,)).fetchone()
    require(row, "missing pipeline payload")
    value = check(parse(decode_payload(row[0])))
    require(digest(value) == key, "damaged pipeline payload")
    return value


def commit_pipeline(db, run, task, steps, values):
    from .storage import RouteHold
    require([s["name"] for s in steps] == pipeline_order(task), "pipeline trace")
    for step in steps:
        name = step["name"]
        if pipeline_bind(db, task, name)[1] != step["activation"]:
            raise RouteHold("approval_changed")
        require(digest(values[name]) == step["output"], "pipeline result changed")
        db.execute("INSERT INTO pipeline_values VALUES(?,?,?,?)",
                   (run, name, step["signature"], store_value(db, values[name])))
    db.execute("DELETE FROM pipeline_progress WHERE run=?", (run,))


def prepare_pipeline(path, refresh=False):
    """Create a new pinned TaskSpec. Never overwrite, enqueue or promote."""
    import uuid
    from pathlib import Path
    from .node import bounded
    from .registry import registry, read
    from .storage import safe_dir, publish
    from .task import validate, fields
    task = parse(bounded(path, 65536))
    require(type(task) is dict and task.get("family") == "backend.pipeline"
            and type(task.get("case")) is dict, "pipeline required")
    steps = task["case"].get("steps")
    require(type(steps) is dict and 1 <= len(steps) <= 32, "pipeline size")
    if refresh:
        validate(task)
    changes = []
    with registry() as db:
        for key, step in steps.items():
            fields(step, "node version sha256 args" if refresh else "node args")
            require(type(step["node"]) is str, "node id")
            row = db.execute("SELECT version FROM active WHERE node=?", (step["node"],)).fetchone()
            require(row, "inactive step")
            body = read(db, step["node"], row[0])
            changes.append(dict(step=key, node=step["node"], previous=step.get("version"), version=row[0]))
            step.update(version=row[0], sha256=digest(body))
        validate(task)
        for key in pipeline_order(task):
            pipeline_bind(db, task, key)
    raw = canonical(task).encode()
    require(len(raw) <= 65536, "pinned task exceeds 64 KiB")
    folder = safe_dir(safe_dir(Path(".axi")) / "pipelines")
    name = uuid.uuid4().hex + ".json"
    publish(folder, name, raw)
    return dict(file=str(folder / name), sha256=digest(task), steps=changes)

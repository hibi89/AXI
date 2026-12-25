"""Frozen development-only reuse. Never import authored reference expressions."""
from .expression import Program
from .node import export, resolve
from .registry import registry, read, state
from .task import canonical, digest, require
from .transform import EVALUATOR, FAMILY, POLICY, compatible, signature

ARMS = ("B0", "B1", "B2", "B3", "B4", "B5")


def freeze(requests):
    allowed = {signature(r["request"], r["inputs"]) for r in requests if r["split"] == "development"}
    entries = {}
    with registry() as db:
        for node, version in db.execute("SELECT node, version FROM active WHERE node LIKE 'transform.%'"):
            body = read(db, node, version)
            binding = body["binding"]
            key = binding["request_digest"]
            if (body["origin"].startswith("fixture:") or key not in allowed or body["family"] != FAMILY or binding["evaluator"] != EVALUATOR
                    or binding["environment"] != "cpu" or binding["policy"] != POLICY
                    or binding["capabilities"] != ["scratch-write"]):
                continue
            require(state(db, node, version) == "promoted", "inactive entry")
            entries.setdefault(key, []).append(body)
    return entries


def authorize(body):
    node, version = body["node"], body["version"]
    with registry() as db:
        row = db.execute("SELECT version FROM active WHERE node=?", (node,)).fetchone()
        require(row == (version,) and state(db, node, version) == "promoted" and
                read(db, node, version) == body, "version changed during experiment")


def find(request, entries):
    if request["split"] != "development":
        return None
    key = signature(request["request"], request["inputs"])
    hits = entries.get(key, [])
    # No oracle-dependent tie breaking.
    if len(hits) == 1:
        return hits[0]
    return None


def preflight(body, probes):
    authorize(body)
    require(all(compatible(body["binding"]["schema"], args) for args, _ in probes),
            "incompatible input schema")


def choose(body, arm, cache):
    key = digest(body)
    if arm == "B3":
        source = body["plan"]["expression"]
        return Program(source), source, "procedure"
    require(arm in ("B4", "B5"), "replay arm")
    if arm == "B5" and key in cache:
        program, source = cache[key]
        return program, source, "compiled-reuse"
    blob, meta = export(body)
    plan, _ = resolve(blob, meta, body)
    source = plan["expression"]
    program = Program(source)
    if arm == "B5":
        cache[key] = (program, source)
    return program, source, "axnode"

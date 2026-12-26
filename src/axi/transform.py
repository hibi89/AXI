"""Operator-reviewed, pure transformations for arbitrary synthetic JSON contracts."""
import keyword
import re
import time

from .backend40 import ERRORS, score, solve
from .expression import Program, check, FUNCTIONS
from .registry import event, read, registry, state
from .task import canonical, digest, fields, parse, require

FAMILY = "backend.transform"
POLICY = "json-pure.v1"
EVALUATOR = "transform-exact.v1"
TYPES = {"str": str, "int": int, "bool": bool, "list": list, "dict": dict, "null": type(None)}


def signature(request, names):
    return digest([request, sorted(names), POLICY])


def contract(t):
    require(t["family"] == FAMILY and not t["input_refs"]
            and t["evaluator_version"] == EVALUATOR and t["requirements"] ==
            [dict(id="R1", text=t["objective"], weight=100, critical=True, acceptance_ref=EVALUATOR)],
            "transform contract")
    args = t["case"]
    require(type(args) is dict and 0 < len(args) <= 32 and len(t["objective"]) <= 4096,
            "transform size")
    check(args)
    for key in args:
        require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,47}", key) and not keyword.iskeyword(key)
                and key not in FUNCTIONS, "invalid or reserved variable")
    schema = {k: type(v).__name__ if v is not None else "null" for k, v in args.items()}
    pin = signature(t["objective"], args)
    binding = dict(request_digest=pin, schema=schema, evaluator=EVALUATOR,
                   environment=t["environment_fingerprint"], policy=POLICY,
                   capabilities=t["approved_capabilities"])
    return "transform." + digest(binding), binding


def compatible(schema, values):
    return type(values) is dict and set(schema) == set(values) and all(
        type(values[k]) is TYPES[tag] for k, tag in schema.items())


def lookup(t):
    node, binding = contract(t)
    with registry() as db:
        row = db.execute("SELECT version FROM active WHERE node=?", (node,)).fetchone()
        if not row:
            return None
        body = read(db, node, row[0])
        require(body["binding"] == binding and state(db, node, row[0]) == "promoted",
                "inactive transform")
        return body


def propose(t, model, failure=None):
    task = t["objective"]
    if failure:
        task += (" A previous solution raised " + failure +
                 " on a valid input. Handle boundary cases without changing the requested behavior.")
    request = dict(request=task, inputs=sorted(t["case"]))
    _, source = solve(request, model, 0)
    from .model import request as local_transport
    origin = ("ollama:" if model.transport is local_transport else "fixture:") + model.model
    return source, origin


def run(t, model=None, supplied=None, approved=None):
    node, binding = contract(t)
    start = time.perf_counter_ns()
    body = approved
    if body is not None:
        require(body["node"] == node and body["binding"] == binding, "package scope")
    elif supplied is None:
        body = lookup(t)
    if body:
        source = body["plan"]["expression"]
        origin = body["origin"]
        route = "AXNODE" if approved else "L2"
    elif supplied is not None:
        fields(supplied, "expression")
        source = supplied["expression"]
        origin, route = "operator", "L1"
    elif model is not None:
        source, origin = propose(t, model)
        route = "L3"
    else:
        raise NotImplementedError("no verified transform or selected model")
    recovery = None
    program = Program(source)
    try:
        value = program.run(t["case"])
    except (ArithmeticError, LookupError, TypeError) as exc:
        # Never replace an explicitly pinned package, an operator expression or a quota denial.
        if route != "L2" or model is None:
            raise ValueError("invalid transformation") from exc
        recovery = dict(node=node, version=body["version"], digest=digest(body),
                        reason=type(exc).__name__, phase="execute")
        source, origin = propose(t, model, recovery["reason"])
        route, body = "L3", None
        try:
            value = Program(source).run(t["case"])
        except ERRORS as retry:
            raise ValueError("repair failed") from retry
    except ERRORS as exc:
        raise ValueError("invalid transformation") from exc
    metrics = dict(route=route, origin=origin, model_calls=len(model.history) if model else 0,
                   usage=model.history if model else [], plan={"expression": source},
                   binding=digest(binding), elapsed_ns=time.perf_counter_ns()-start,
                   assessment="operator-validated" if body else "unverified")
    if recovery:
        metrics["recovery"] = recovery
    if body:
        metrics.update(node=node, version=body["version"], digest=digest(body))
    return {"value": value}, metrics


def draft(db, t, trace, run_id):
    node, binding = contract(t)
    receipt = trace[-2]["detail"]
    require(receipt["route"] in ("L1", "L3") and receipt["binding"] == digest(binding),
            "only new solutions can produce a draft")
    program = Program(receipt["plan"]["expression"])
    require(digest({"value": program.run(t["case"])}) == trace[-1]["detail"]["artifact"],
            "source output mismatch")
    version = db.execute("SELECT coalesce(max(version),0)+1 FROM versions WHERE node=?",
                         (node,)).fetchone()[0]
    body = dict(node=node, version=version, family=FAMILY, name="transform.axnode",
                plan=receipt["plan"], source_run=run_id, binding=binding, evaluator=EVALUATOR,
                policy=POLICY, effect="pure", origin=receipt["origin"])
    if "recovery" in receipt:
        body["recovery"] = receipt["recovery"]
    db.execute("INSERT INTO versions VALUES(?,?,?,?)", (node, version, canonical(body), digest(body)))
    event(db, node, version, "draft", {"trace": digest(trace)})
    return body


def verify(db, body, probes):
    require(type(probes) is list and 3 <= len(probes) <= 64, "provide 3..64 validation pairs")
    source_spec = parse(db.execute("SELECT spec FROM tasks WHERE id=?", (body["source_run"],)).fetchone()[0])
    source_key = digest(source_spec["case"])
    repair = "recovery" in body
    prior = set() if repair else {source_key}
    targets = set()
    for pair in probes:
        require(type(pair) is list and len(pair) == 2, "pair format")
        inputs, expected = pair
        check(inputs)
        check(expected)
        require(compatible(body["binding"]["schema"], inputs) and digest(inputs) not in prior,
                "validation inputs must be independent and compatible")
        prior.add(digest(inputs))
        targets.add(digest(expected))
    if repair:
        require(source_key in prior and len(prior) >= 4, "include failed input and three independent pairs")
    require(len(targets) >= 2, "no discriminating target")
    program = Program(body["plan"]["expression"])
    count, errors = score(program, probes)
    result = "validated" if count == len(probes) else "quarantined"
    evidence = dict(checker=EVALUATOR, passed=count, n=len(probes), errors=errors,
                    suite_digest=digest(probes), version_digest=digest(body))
    event(db, body["node"], body["version"], result, evidence)
    return dict(state=result, **evidence)

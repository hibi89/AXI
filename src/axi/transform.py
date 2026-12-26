"""Operator-reviewed, pure transformations for arbitrary synthetic JSON contracts."""
import keyword
import re
import time

from .backend40 import ERRORS, score, solve
from .expression import Program, check, FUNCTIONS
from .registry import timed_event, read, registry, state
from .storage import checked_spec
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


def activation(db, body):
    ref = body["node"], body["version"]
    current = db.execute("SELECT version FROM active WHERE node=?", ref[:1]).fetchone()
    last = db.execute("SELECT seq,action FROM changes WHERE node=? AND version=? ORDER BY seq DESC LIMIT 1",
                      ref).fetchone()
    if current != ref[1:] or not last or last[1] != "promoted":
        raise PermissionError("inactive expression")
    return last[0]


def _review_key(t, body, seq):
    return digest(["exact-result.v1", t, digest(body), seq])


def _prior(db, run, t, body, seq):
    rows = db.execute("SELECT state,detail FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 2",
                      (run,)).fetchall()
    require([r[0] for r in rows] == ["COMPLETED", "EVALUATING"], "completed transform required")
    meta = parse(rows[1][1])
    require(meta["route"] == "L2" and meta.get("activation") == seq and
            meta.get("digest") == digest(body) and meta.get("binding") == digest(body["binding"]),
            "approved expression execution required")
    recorded, checksum = checked_spec(db, run)
    require(checksum == digest(t) and canonical(recorded) == canonical(t), "input mismatch")
    return parse(rows[0][1])["artifact"]


def review_result(run, expected=None, through=None, *, withdraw=False):
    from datetime import date
    from .assets import today
    from .storage import matches, safe_dir
    from pathlib import Path
    with registry() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS result_reviews(
            seq INTEGER PRIMARY KEY, lookup TEXT NOT NULL, source TEXT REFERENCES tasks(id),
            artifact TEXT NOT NULL, through_date TEXT NOT NULL, allowed INTEGER NOT NULL)""")
        db.execute("CREATE INDEX IF NOT EXISTS exact_results ON result_reviews(lookup,seq)")
        for op in ("UPDATE", "DELETE"):
            db.execute(f"""CREATE TRIGGER IF NOT EXISTS immutable_review_{op} BEFORE {op} ON result_reviews
                           BEGIN SELECT RAISE(ABORT,'immutable review'); END""")
        t, _ = checked_spec(db, run)
        name, binding = contract(t)
        selected = db.execute("SELECT version FROM active WHERE node=?", (name,)).fetchone()
        require(selected, "no active expression")
        body = read(db, name, selected[0])
        seq = activation(db, body)
        require(body["binding"] == binding and body["effect"] == "pure", "scope")
        artifact = _prior(db, run, t, body, seq)
        key = _review_key(t, body, seq)
        if withdraw:
            old = db.execute("SELECT source,allowed FROM result_reviews WHERE lookup=? ORDER BY seq DESC LIMIT 1",
                             (key,)).fetchone()
            require(old == (run, 1), "not the active confirmation")
            through = today().isoformat()
        else:
            fields(expected, "value")
            check(expected["value"])
            require(type(through) is str and date.fromisoformat(through) >= today(), "expired confirmation")
            require(digest(expected) == artifact and
                    matches(safe_dir(Path(".axi/objects")) / artifact, canonical(expected).encode()),
                    "expected result mismatch")
        db.execute("INSERT INTO result_reviews(lookup,source,artifact,through_date,allowed) VALUES(?,?,?,?,?)",
                   (key, run, artifact, through, int(not withdraw)))
        return dict(status="WITHDRAWN" if withdraw else "CONFIRMED", run_id=run, through=through)


def confirmed(db, t, body, seq):
    from datetime import date
    from .assets import today
    from .storage import matches
    from .node import bounded
    from pathlib import Path
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='result_reviews'").fetchone():
        return None
    key = _review_key(t, body, seq)
    row = db.execute("""SELECT seq,source,artifact,through_date,allowed FROM result_reviews
                        WHERE lookup=? ORDER BY seq DESC LIMIT 1""", (key,)).fetchone()
    if not row or row[4] != 1 or date.fromisoformat(row[3]) < today():
        return None
    review, previous, checksum, through, _ = row
    require(re.fullmatch("[0-9a-f]{64}", checksum) and _prior(db, previous, t, body, seq) == checksum,
            "confirmation mismatch")
    folder = Path(".axi/objects")
    require(folder.is_dir() and not folder.is_symlink() and
            not getattr(folder.lstat(), "st_file_attributes", 0) & 1024, "unsafe object folder")
    path = folder / checksum
    raw = bounded(path, 1048576)
    result = parse(raw)
    require(digest(result) == checksum and matches(path, canonical(result).encode()), "result corruption")
    return result, dict(review=review, source=previous, through=through, artifact=checksum)


def lookup(t, *, automatic=False, connection=None):
    if connection is None:
        with registry() as db:
            return _lookup(db, t, automatic)
    from .storage import check_workspace
    require(not connection.in_transaction, "unexpected transaction")
    with connection:
        connection.execute("BEGIN")
        check_workspace(connection)
        if not connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='active'").fetchone():
            return (None, None, None) if automatic else None
        return _lookup(connection, t, automatic)


def _lookup(db, t, automatic):
    node, binding = contract(t)
    row = db.execute("SELECT version FROM active WHERE node=?", (node,)).fetchone()
    if not row:
        return (None, None, None) if automatic else None
    body = read(db, node, row[0])
    require(body["binding"] == binding and state(db, node, row[0]) == "promoted",
            "inactive transform")
    from .registry import source_mismatch
    mismatch = source_mismatch(db, body, t)
    if mismatch:
        from .storage import RouteHold, PackageHold
        raise (RouteHold if automatic else PackageHold)(mismatch)
    check_induced_scope(body, t["case"])
    if automatic:
        seq = activation(db, body)
        return body, seq, confirmed(db, t, body, seq)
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


def preflight(task, body, hit):
    """Check bounded execution, not semantic correctness. Do not publish the value."""
    started = time.perf_counter_ns()
    try:
        if hit is not None:
            value = hit[0]
            steps = 0
        else:
            program = Program(body["plan"]["expression"])
            value = {"value": program.run(task["case"])}
            steps = program.limit - program.remaining
        result = dict(status="PASS", result_digest=digest(value), instructions=steps)
    except ERRORS as exc:
        reason = ("input_arithmetic" if isinstance(exc, ArithmeticError) else
                  "input_missing" if isinstance(exc, LookupError) else
                  "input_type" if isinstance(exc, TypeError) else "expression_rejected")
        result = dict(status="HOLD", reason=reason)
    return dict(result, elapsed_ns=time.perf_counter_ns()-started, model_calls=0,
                semantic_check=False)


def retry_plan(body, seq, hit):
    if body is None:
        return None
    return dict(node=body["node"], version=body["version"], activation=seq, digest=digest(body),
                route="L0" if hit else "L2", review=hit[1]["review"] if hit else None,
                artifact=hit[1]["artifact"] if hit else None)


def run(t, model=None, supplied=None, approved=None, *, automatic=False, connection=None,
        expected_plan=None):
    node, binding = contract(t)
    start = time.perf_counter_ns()
    body = approved
    seq = None
    if automatic:
        require(approved is None and supplied is None, "explicit override")
        body, seq, hit = lookup(t, automatic=True, connection=connection)
        if expected_plan is not None and (model is not None or retry_plan(body, seq, hit) != expected_plan):
            from .storage import RouteHold
            raise RouteHold("retry_plan_changed")
        if hit is not None:
            result, proof = hit
            return result, dict(route="L0", model_calls=0, usage=[], node=node, version=body["version"],
                                digest=digest(body), binding=digest(binding), activation=seq, reuse=proof,
                                elapsed_ns=time.perf_counter_ns()-start, assessment="operator-confirmed")
    elif body is not None:
        require(body["node"] == node and body["binding"] == binding, "package scope")
    elif supplied is None:
        body = lookup(t)
    if body:
        check_induced_scope(body, t["case"])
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
    if body and seq is not None:
        metrics["activation"] = seq
    if body:
        metrics.update(node=node, version=body["version"], digest=digest(body))
    return {"value": value}, metrics


def _example_scope(schema, values):
    if not compatible(schema, values) or sorted(schema.values()) != ["int", "list"]:
        return False
    for name, kind in schema.items():
        items = values[name] if kind == "list" else [values[name]]
        if not all(type(n) is int and n >= 0 for n in items):
            return False
    return True


def check_induced_scope(body, inputs):
    if "induction" in body and not _example_scope(body["binding"]["schema"], inputs):
        from .storage import RouteHold
        raise RouteHold("outside_example_scope")


def _separating_input(names, matches, known, repeated=None):
    """Choose a small synthetic input with the most distinct answers, without suggesting one."""
    best, rank = None, (0, 1)
    programs = [Program(expr) for expr in matches]
    for items in ([1], [2, 3], [], [0], [3, 1, 2]):
        for value in (1, 2, 0, 4, 7):
            inputs = {names["list"]: items, names["int"]: value}
            if digest(inputs) in known:
                continue
            values = [p.run(inputs) for p in programs]
            count = len({canonical(v) for v in values})
            # A repeated answer keeps the example gate closed, even for one candidate.
            differing = 0 if repeated is None else sum(v != repeated for v in values)
            if repeated is not None and not differing:
                continue
            if (differing, count) > rank:
                best, rank = inputs, (differing, count)
                if count == len(programs) and (repeated is None or differing == len(programs)):
                    return best
    return best


def _before_cap(expression, ceiling):
    """Check actual pre-limit values. A result equal to the limit alone is insufficient."""
    import ast
    root = Program(expression).root
    require(isinstance(root, ast.Call) and root.func.id == "min" and len(root.args) == 2
            and isinstance(root.args[0], ast.Constant) and root.args[0].value == ceiling,
            "ceiling not preserved")
    return Program(ast.unparse(root.args[1]))


def _cap_coverage(expression, ceiling, examples):
    base = _before_cap(expression, ceiling)
    values = [base.run(x) for x, _ in examples]
    return len({v for v in values if v < ceiling}) >= 2 and max(values) > ceiling


def _band_rules(names, band):
    low, high, amount = band
    total = f"sum({names['list']})"
    delta = f"({amount} if {low}<={total}<={high} else 0)"
    choices = {}
    for base in (total, f"{total}-{names['int']}"):
        choices[f"{base}-{delta}"] = base
        if base == total and amount <= low:
            continue
        choices[f"max(0,{base}-{delta})"] = f"max(0,{base})"
    return choices


def _band_covered(schema, expression, band, pairs, *, boundaries=False):
    names = {v:k for k,v in schema.items()}
    base = _band_rules(names, band).get(expression)
    if not base:
        return False
    ordinary = Program(base)
    low, high, _ = band
    totals = set()
    changed = outside = False
    for case, y in pairs:
        n = sum(case[names["list"]])
        totals.add(n)
        if low <= n <= high:
            changed |= ordinary.run(case) != y
        else:
            outside = True
    return changed and outside and (not boundaries or {low-1,low,high,high+1} <= totals)


def induce(task, examples, approve=None, *, ceiling=None, band=None, infer_ceiling=False):
    """Find a unique program in a fixed grammar. Only a matching receipt may create a draft."""
    from .task import validate
    from .storage import submit, execute
    started = time.perf_counter_ns()
    validate(task)
    node, binding = contract(task)
    schema = binding["schema"]
    require(task["approved_capabilities"] == ["scratch-write"], "write approval required")
    if not _example_scope(schema, task["case"]):
        return dict(status="HOLD", reason="outside_example_scope")
    if type(examples) is not list or not 3 <= len(examples) <= 32:
        return dict(status="HOLD", reason="example_count")
    pairs = {}
    for pair in examples:
        if type(pair) is not list or len(pair) != 2:
            return dict(status="HOLD", reason="invalid_example")
        inputs, expected = pair
        check(inputs)
        check(expected)
        if type(expected) is not int or not _example_scope(schema, inputs):
            return dict(status="HOLD", reason="outside_example_scope")
        key = digest(inputs)
        if key in pairs:
            return dict(status="HOLD", reason="duplicate_example")
        pairs[key] = digest(pair)
    if digest(task["case"]) not in pairs:
        return dict(status="HOLD", reason="insufficient_examples")
    names = {kind: name for name, kind in schema.items()}
    number = names["int"]
    candidates = []
    for fn in ("sum", "len"):
        base = f"{fn}({names['list']})"
        candidates.extend([base, f"{base}+{number}", f"{base}-{number}",
                           f"max(0,{base}-{number})", f"{base}*{number}", f"min({base},{number})"])
    if type(infer_ceiling) is not bool or (infer_ceiling and (band is not None or ceiling is not None)):
        return dict(status="HOLD", reason="conflicting_search", model_calls=0)
    if infer_ceiling:
        # A clipped maximum is the only finite cap identifiable from these observations.
        ceiling = max(y for _, y in examples)
        if not 2 <= ceiling < 2**63:
            return dict(status="HOLD", reason="no_cap_evidence", model_calls=0)
    if band is not None:
        if (ceiling is not None or type(band) is not list or len(band) != 3
                or not all(type(n) is int and 0 < n < 2**63 for n in band)
                or not band[0] < band[1] or band[2] >= band[1]):
            return dict(status="HOLD", reason="invalid_band", model_calls=0)
        candidates = list(_band_rules(names, band))
    if ceiling is not None:
        if type(ceiling) is not int or not 2 <= ceiling < 2**63:
            return dict(status="HOLD", reason="invalid_ceiling", model_calls=0)
        candidates = [f"min({ceiling},{expr})" for expr in candidates[:4]]
    matches = [expr for expr in candidates if not score(Program(expr), examples)[1]]
    if len({y for _, y in examples}) < 2:
        # One repeated answer cannot justify promotion, even with a single match.
        hold = dict(status="HOLD", reason="insufficient_examples",
                    candidates=len(candidates), matches=len(matches), model_calls=0)
        if matches and len(examples) < 32:
            example = _separating_input(names, matches, pairs, repeated=examples[0][1])
            if example is not None:
                hold["next_input"] = example
        return hold
    if len(matches) != 1:
        hold = dict(status="HOLD", reason="ambiguous_rule" if matches else "no_matching_rule",
                    candidates=len(candidates), matches=len(matches), model_calls=0)
        if matches and len(examples) < 32:
            example = _separating_input(names, matches, pairs)
            if example is not None:
                hold["next_input"] = example
        return hold
    if ceiling is not None and not _cap_coverage(matches[0], ceiling, examples):
        return dict(status="HOLD", reason="ceiling_coverage", candidates=len(candidates),
                    matches=1, model_calls=0)
    if infer_ceiling:
        ordinary = _before_cap(matches[0], ceiling)
        raw_values = {ordinary.run(x) for x, _ in examples}
        overflow = {v for v in raw_values if v > ceiling}
        if len(overflow) < 2:
            hold = dict(status="HOLD", reason="probe_ceiling", model_calls=0,
                        matches=1, candidates=len(candidates))
            if len(examples) < 32:
                for delta in range(3, 3+len(examples)+1):
                    total = ceiling+delta
                    probe = {names["list"]:[total], number:0}
                    if total not in raw_values and digest(probe) not in pairs:
                        hold["next_input"] = probe
                        break
            return hold
    if band is not None and not _band_covered(schema, matches[0], band, examples):
        return dict(status="HOLD", reason="band_coverage", candidates=len(candidates),
                    matches=1, model_calls=0)
    plan = dict(expression=matches[0])
    provenance = dict(grammar="nonnegative-list.v1", pairs=pairs, candidates=len(candidates))
    if band is not None:
        provenance.update(grammar="discount-band.v1", band=band)
    if ceiling is not None:
        provenance.update(grammar="capped-sum.v1", ceiling=ceiling)
    if infer_ceiling:
        provenance["inferred"] = True
    receipt = digest([task, plan, provenance])
    summary = dict(plan=plan, evidence=receipt, node=node, examples=len(pairs),
                   grammar=provenance["grammar"], candidates=len(candidates), model_calls=0)
    if infer_ceiling:
        summary["inferred_ceiling"] = ceiling
    if approve is None:
        return dict(summary, status="PROPOSED")
    if approve != receipt:
        return dict(status="HOLD", reason="proposal_changed")

    def solve(t):
        require(digest(t) == digest(task), "input changed")
        result, metrics = run(t, supplied=plan)
        require(pairs[digest(t["case"])] == digest([t["case"], result["value"]]), "source mismatch")
        metrics.update(origin=provenance["grammar"], induction=provenance, proposal=receipt)
        return result, metrics

    run_id = submit(task)
    trace = execute(run_id, solve)["events"]
    require(trace[-1]["state"] == "COMPLETED", "source did not complete")
    # Lifecycle adds this source attempt separately. Keep search and submission overhead.
    source_ns = trace[-1]["detail"]["attempt_ns"]
    require(type(source_ns) is int and 0 <= source_ns <= time.perf_counter_ns()-started,
            "invalid first attempt interval")
    with registry() as db:
        body = draft(db, task, trace, run_id, started=started+source_ns)
    return dict(summary, status="DRAFT", version=body["version"], source_run=run_id)


def draft(db, t, trace, run_id, *, started=None):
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
    if "induction" in receipt:
        require(digest([t, body["plan"], receipt["induction"]]) == receipt["proposal"],
                "induction trace mismatch")
        body["induction"] = receipt["induction"]
    if "recovery" in receipt:
        body["recovery"] = receipt["recovery"]
    db.execute("INSERT INTO versions VALUES(?,?,?,?)", (node, version, canonical(body), digest(body)))
    timed_event(db, node, version, "draft", {"trace": digest(trace)}, started=started)
    return body


def regressions(db, node):
    """Keep raw private cases outside the registry, bind both input and expected value."""
    required = {}
    for (raw,) in db.execute("SELECT evidence FROM changes WHERE node=? AND action='quarantined'", (node,)):
        for key, pair in parse(raw).get("regressions", {}).items():
            require(required.setdefault(key, pair) == pair, "conflicting regression evidence")
    return required


def require_regressions(db, node, version):
    required = regressions(db, node)
    if required:
        row = db.execute("SELECT evidence FROM changes WHERE node=? AND version=? AND action='validated'",
                         (node, version)).fetchone()
        require(row and required.items() <= parse(row[0]).get("regressions", {}).items(),
                "new counterexamples require a newly verified draft")


class CoverageHold(ValueError):
    """Incomplete evidence. Retain the draft and return only coverage counts."""
    def __init__(self, missing, total):
        self.missing, self.total = missing, total
        super().__init__(f"untested conditional arms: {missing}/{total}")


class _RepairCheck(Program):
    """Record actual visits to conditional arms during the ordinary scoring pass."""
    def __init__(self, text):
        import ast
        super().__init__(text)
        self.pending = {arm for node in ast.walk(self.root) if isinstance(node, ast.IfExp)
                        for arm in (node.body, node.orelse)}
        self.arms = len(self.pending)

    def visit(self, node, env):
        self.pending.discard(node)
        return super().visit(node, env)


def _lesson_file(checksum):
    from pathlib import Path
    from .storage import _directory, _file_info
    from .node import bounded
    require(type(checksum) is str and re.fullmatch("[a-f0-9]{64}", checksum), "invalid check reference")
    folder = Path(".axi") / "checks"
    _directory(folder.parent)
    _directory(folder)
    path = folder / (checksum + ".json")
    _file_info(path)
    pairs = parse(bounded(path, 65536))
    require(type(pairs) is list and digest(pairs) == checksum, "check file changed")
    return pairs


def pin_rejected(node, version, checksum, *, approve=None):
    """Only an operator can turn an incorrect draft answer into a mandatory future check."""
    from .storage import _binding
    started = time.perf_counter_ns()
    with registry() as db:
        body = read(db, node, version)
        require("induction" in body and digest(body) == checksum and
                state(db, node, version) == "quarantined", "rejected lesson required")
        require(not db.execute("SELECT 1 FROM active WHERE node=?", (node,)).fetchone(),
                "revalidate the active rule instead")
        seq, raw = db.execute("SELECT seq,evidence FROM changes WHERE node=? AND version=? "
                              "ORDER BY seq DESC LIMIT 1", (node, version)).fetchone()
        event = parse(raw)
        require(event.get("action") is None and event.get("checker") == EVALUATOR
                and event.get("version_digest") == checksum and event.get("errors")
                and not db.execute("SELECT 1 FROM changes WHERE node=? AND version=? AND action='validated'",
                                   (node, version)).fetchone(), "initial check failure required")
        suite = _lesson_file(event["suite_digest"])
        require(len(suite) == event["n"] and 3 <= len(suite) <= 64, "unexpected check count")
        passed, errors = score(Program(body["plan"]["expression"]), suite)
        require(passed == event["passed"] and errors == event["errors"], "failure changed")
        required = regressions(db, node)
        additions = []
        for i, _ in errors:
            pair = suite[i]
            key = digest(pair[0])
            if key in required:
                require(required[key] == digest(pair), "conflicting answer")
            else:
                additions.append(pair)
        require(additions and len(required)+len(additions) <= 32, "no new checks or file review required")
        last = db.execute("SELECT max(seq) FROM changes WHERE node=?", (node,)).fetchone()[0]
        proof = digest(["pin-lesson.v1", _binding(db), node, version, checksum, last, seq, event, additions])
        if approve is None:
            return dict(status="PROPOSED", pairs=additions, evidence=proof)
        require(approve == proof, "review changed")
        evidence = dict(action="pin-lesson.v1", source=seq, suite_digest=event["suite_digest"],
                        version_digest=checksum, proof=proof,
                        regressions={digest(x):digest([x,y]) for x,y in additions})
        timed_event(db, node, version, "quarantined", evidence, started=started)
        return dict(status="PINNED", count=len(additions))


def _pinned_cases(db, node):
    required = regressions(db, node)
    if not required:
        return []
    found = {}
    for (raw,) in db.execute("SELECT evidence FROM changes WHERE node=? AND action='quarantined' "
                             "ORDER BY seq", (node,)):
        event = parse(raw)
        if event.get("action") != "pin-lesson.v1":
            continue
        for pair in _lesson_file(event["suite_digest"]):
            key = digest(pair[0])
            if event["regressions"].get(key) == digest(pair):
                found[key] = pair
    require({k:digest(v) for k,v in found.items()} == required, "include prior counterexamples via file")
    return list(found.values())


def _lesson_challenge(db, node, version, checksum):
    body = read(db, node, version)
    require(digest(body) == checksum and state(db, node, version) == "draft" and "induction" in body,
            "draft changed")
    pinned = _pinned_cases(db, node)
    task, _ = checked_spec(db, body["source_run"])
    require(contract(task) == (node, body["binding"]), "source changed")
    fields_by_type = {v:k for k,v in body["binding"]["schema"].items()}
    items, scalar = fields_by_type["list"], fields_by_type["int"]
    used = set(body["induction"]["pairs"])
    require(3 <= len(used) <= 32, "unexpected training size")
    used.update(digest(x) for x, _ in pinned)
    cases = []
    # Skip both training cases and previously confirmed counterexamples.
    ceiling = body["induction"].get("ceiling")
    groups = (lambda i: ([], 7+i), lambda i: ([0, 4+i], 0),
              lambda i: ([1, 0, 2], 8+i), lambda i: ([81+i, 39], 5))
    if ceiling is not None:
        groups = (lambda i: ([0]*i, 0), lambda i: ([0]*i, 1),
                  lambda i: ([ceiling-1]+[0]*i, 0), lambda i: ([ceiling+1]+[0]*i, 0))
    if "band" in body["induction"]:
        low, high, _ = body["induction"]["band"]
        groups = tuple(lambda i, n=n: ([n]+[0]*i, low if n == low-1 else 0) for n in (low-1, low, high, high+1))
    for make in groups:
        for i in range(len(used)+1):
            values, number = make(i)
            case = {items:values, scalar:number}
            if digest(case) not in used:
                cases.append(case)
                break
    require(len(cases) == 4, "no fresh inputs")
    data = dict(objective=task["objective"], items=items, scalar=scalar, cases=cases)
    if pinned:
        data["pinned"] = pinned
    return data, body


def lesson_challenge(node, version, checksum):
    with registry() as db:
        return _lesson_challenge(db, node, version, checksum)[0]


def _reask(db, body, data):
    """Recover only inputs. Old answers do not authorize a new validation."""
    from .storage import _binding
    node = body["node"]
    used = {digest(x) for x in data["cases"]}
    used.update(digest(x) for x, _ in data.get("pinned", ()))
    extra = []
    events = []
    rows = db.execute("SELECT version,seq,evidence FROM changes WHERE node=? "
                      "AND action='quarantined' ORDER BY seq DESC LIMIT 65", (node,)).fetchall()
    require(len(rows) <= 64, "review history by file")
    for version, seq, raw in rows:
        event = parse(raw)
        if (event.get("action") is not None or event.get("checker") != EVALUATOR
                or not event.get("errors")):
            continue
        prior = read(db, node, version)
        if "induction" not in prior:
            continue
        require(event["version_digest"] == digest(prior), "rejected version changed")
        suite = _lesson_file(event["suite_digest"])
        require(len(suite) == event["n"] and 3 <= len(suite) <= 64, "unexpected check count")
        events.append(seq)
        for index, _ in event["errors"]:
            require(type(index) is int and 0 <= index < len(suite), "unknown failure")
            case = suite[index][0]
            key = digest(case)
            if key in used:
                continue
            require(key not in body["induction"]["pairs"], "rejected input used in training")
            require(_example_scope(body["binding"]["schema"], case), "incompatible input")
            extra.append(case)
            used.add(key)
            require(len(extra) <= 16, "review failed inputs by file")
    return dict(data, reask=extra, review=digest(["reask.v1", _binding(db), events, digest(body)]))


def review_challenge(node, version, checksum):
    with registry() as db:
        data, body = _lesson_challenge(db, node, version, checksum)
        return _reask(db, body, data)


def check_lesson(node, version, checksum, challenge, answers, *, extra=None, reanswers=None):
    """Use only operator answers for the pinned draft. Preserve the checks for later review."""
    from pathlib import Path
    from .storage import safe_dir, publish
    from .node import bounded
    started = time.perf_counter_ns()
    require(type(answers) is list and len(answers) == 4 and
            all(type(x) is int and x.bit_length() <= 96 for x in answers) and
            len(set(answers)) >= 2, "need distinct integer answers")
    with registry() as db:
        actual, body = _lesson_challenge(db, node, version, checksum)
        if reanswers is not None:
            actual = _reask(db, body, actual)
            require(type(reanswers) is list and len(reanswers) == len(actual["reask"])
                    and all(type(x) is int and x.bit_length() <= 96 for x in reanswers),
                    "answer every repeated question")
        require(digest(actual) == digest(challenge), "questions changed")
        probes = [[case,y] for case,y in zip(actual["cases"], answers)]
        if extra is not None:
            require(type(extra) is list and len(extra) == 2, "one boundary pair")
            case, answer = extra
            check(case)
            require(type(case) is dict and _example_scope(body["binding"]["schema"], case)
                    and type(answer) is int and answer.bit_length() <= 96, "invalid boundary example")
            require(case not in actual["cases"] and digest(case) not in body["induction"]["pairs"],
                    "boundary input must be independent")
            probes.append([case, answer])
        if reanswers is not None:
            probes.extend([[case, y] for case, y in zip(actual["reask"], reanswers)])
        pinned = actual.get("pinned", [])
        require(not extra or all(extra[0] != x for x, _ in pinned), "duplicate pinned check")
        probes.extend(pinned)
        raw = canonical(probes).encode()
        require(len(raw) <= 65536, "validation file too large")
        folder = safe_dir(safe_dir(Path(".axi")) / "checks")
        file = folder / (digest(probes) + ".json")
        try:
            publish(folder, file.name, raw)
        except FileExistsError:
            pass
        require(bounded(file,65536) == raw, "saved checks differ")
        result = verify(db, body, probes, started=started)
        return dict(result, file=str(file))


def verify(db, body, probes, *, started=None):
    required = regressions(db, body["node"])
    require(type(probes) is list and 3 <= len(probes) <= min(512, 64 + len(required)),
            "provide 3..64 validation pairs plus recorded counterexamples")
    source_spec, _ = checked_spec(db, body["source_run"])
    source_key = digest(source_spec["case"])
    repair = "recovery" in body
    prior = set()
    matched = {}
    targets = set()
    for pair in probes:
        require(type(pair) is list and len(pair) == 2, "pair format")
        inputs, expected = pair
        check(inputs)
        check(expected)
        require("induction" not in body or (_example_scope(body["binding"]["schema"], inputs)
                and type(expected) is int), "outside example scope")
        require(compatible(body["binding"]["schema"], inputs) and digest(inputs) not in prior,
                "validation inputs must be independent and compatible")
        key = digest(inputs)
        require(key != source_key or repair or key in required or key in body.get("synthesis", {}).get("pairs", {}), "source case is not independent")
        if key in required:
            matched[key] = digest(pair)
        prior.add(key)
        targets.add(digest(expected))
    trained = set(body.get("induction", {}).get("pairs", {}))
    require(not ((prior & trained) - set(required)) or "synthesis" in body, "training input in validation")
    require(required == matched, "include the recorded counterexamples with their original targets")
    require(len(prior - set(required) - {source_key}) >= 3, "include three independent cases")
    if "synthesis" in body:
        used = body["synthesis"]["pairs"]
        current = {digest(pair[0]): digest(pair) for pair in probes}
        require(used.items() <= current.items(), "include repair cases unchanged")
        require(len(prior - set(used) - set(required) - {source_key}
                    - set(body["synthesis"]["excluded"])) >= 3, "three fresh checks after repair")
    if repair:
        require(source_key in prior and len(prior) >= 4, "include failed input and three independent pairs")
    require(len(targets) >= 2, "no discriminating target")
    synthesized = "synthesis" in body
    program = (_RepairCheck if synthesized else Program)(body["plan"]["expression"])
    count, errors = score(program, probes)
    ceiling = body.get("induction", {}).get("ceiling")
    band = body.get("induction", {}).get("band")
    if band is not None and not errors:
        require(_band_covered(body["binding"]["schema"], body["plan"]["expression"], band, probes,
                              boundaries=True), "band coverage required")
    if ceiling is not None and not errors:
        require(_cap_coverage(body["plan"]["expression"], ceiling, probes), "ceiling coverage required")
    if synthesized and not errors and program.pending:
        raise CoverageHold(len(program.pending), program.arms)
    result = "validated" if count == len(probes) else "quarantined"
    evidence = dict(checker=EVALUATOR, passed=count, n=len(probes), errors=errors,
                    suite_digest=digest(probes), version_digest=digest(body), regressions=matched)
    if synthesized:
        evidence.update(conditional_arms=program.arms, covered_arms=program.arms-len(program.pending))
    timed_event(db, body["node"], body["version"], result, evidence, started=started)
    return dict(state=result, **evidence)


def _assess_revalidation(db, node, version, original, probes):
    body = read(db, node, version)
    require(body["family"] == FAMILY and body["evaluator"] == EVALUATOR
            and body["policy"] == POLICY, "incompatible transform")
    seq = activation(db, body)
    row = db.execute("SELECT evidence FROM changes WHERE node=? AND version=? AND action='validated'",
                     (node, version)).fetchone()
    require(row, "missing validation history")
    baseline = parse(row[0])
    require(baseline["version_digest"] == digest(body) and baseline["checker"] == EVALUATOR
            and baseline["suite_digest"] == digest(original), "original suite mismatch")
    require(type(probes) is list and 3 <= len(probes) <= 64, "provide 3..64 new validation pairs")
    spec, _ = checked_spec(db, body["source_run"])
    seen = {digest(spec["case"]), *(digest(pair[0]) for pair in original)}
    seen.update(body.get("synthesis", {}).get("excluded", []))
    seen.update(body.get("induction", {}).get("pairs", {}))
    for (raw,) in db.execute("SELECT evidence FROM changes WHERE node=? AND version=? AND action='promoted'",
                             (node, version)):
        seen.update(parse(raw).get("new_inputs", []))
    additions = []
    for pair in probes:
        require(type(pair) is list and len(pair) == 2, "pair format")
        inputs, expected = pair
        check(inputs)
        check(expected)
        key = digest(inputs)
        require("induction" not in body or (_example_scope(body["binding"]["schema"], inputs)
                and type(expected) is int), "outside example scope")
        require(compatible(body["binding"]["schema"], inputs) and key not in seen,
                "provide unseen compatible inputs")
        additions.append(key)
        seen.add(key)
    require(len({digest(pair[1]) for pair in probes}) >= 2, "no discriminating target")
    program = Program(body["plan"]["expression"])
    previous, old_errors = score(program, original)
    passed, errors = score(program, probes)
    ok = previous == len(original) and passed == len(probes)
    result = "promoted" if ok else "quarantined"
    evidence = dict(action="revalidate", checker=EVALUATOR, previous_activation=seq,
                    version_digest=digest(body), original_digest=digest(original),
                    original_passed=previous, original_n=len(original), original_errors=old_errors,
                    suite_digest=digest(probes), new_inputs=additions,
                    passed=passed, n=len(probes), errors=errors)
    if not ok:
        evidence["regressions"] = {digest(suite[i][0]): digest(suite[i])
                                   for suite, failures in ((original, old_errors), (probes, errors))
                                   for i, _ in failures}
    return result, evidence


def _record_revalidation(db, node, version, result, evidence, started):
    if result == "quarantined":
        db.execute("DELETE FROM active WHERE node=? AND version=?", (node, version))
    # A successful recheck also starts a new activation, expiring earlier result approvals.
    timed_event(db, node, version, result, evidence, started=started)
    return dict(state=result, **evidence)


def revalidate(node, version, original, probes):
    """Retest a live transform. Only fingerprints and outcomes enter its history."""
    started = time.perf_counter_ns()
    with registry() as db:
        result, evidence = _assess_revalidation(db, node, version, original, probes)
        return _record_revalidation(db, node, version, result, evidence, started)


def _notice(node, version, event):
    require(event.get("action") == "revalidate" and event.get("regressions")
            and event["checker"] == EVALUATOR, "no failed revalidation")
    return dict(format="axi-recheck-notice.v1", node=node, version=version,
                body=event["version_digest"], original=event["original_digest"],
                suite=event["suite_digest"], conflicts=digest(event["regressions"]))


def export_notice(node, version):
    """Export only a fingerprint of failed checks, with no authority or input data."""
    from pathlib import Path
    from .storage import publish, safe_dir
    from .node import bounded
    with registry() as db:
        body = read(db, node, version)
        require(state(db, node, version) == "quarantined", "not quarantined")
        row = db.execute("SELECT evidence FROM changes WHERE node=? AND version=? ORDER BY seq DESC LIMIT 1",
                         (node, version)).fetchone()
        notice = _notice(node, version, parse(row[0]))
        require(digest(body) == notice["body"], "wrong body")
        folder = safe_dir(safe_dir(Path(".axi"))/"notices")
        file = folder / (digest(notice)+".json")
        data = canonical(notice).encode()
        try:
            publish(folder, file.name, data)
        except FileExistsError:
            pass
        require(bounded(file, 4096) == data, "notice conflict")
        return dict(status="EXPORTED", file=str(file), sha256=digest(notice))


def apply_notice(node, version, notice, original, probes, *, approve=None):
    """Recreate failures without trusting the sender or executing imported code."""
    from .storage import _binding
    from .audit import _inspect
    started = time.perf_counter_ns()

    def compare(db):
        fields(notice, "format node version body original suite conflicts")
        require(notice["format"] == "axi-recheck-notice.v1" and notice["node"] == node
                and type(notice["version"]) is int and notice["version"] == version
                and notice["original"] == digest(original) and notice["suite"] == digest(probes)
                and notice["body"] == digest(read(db, node, version)), "notice mismatch")
        require(state(db, node, version) == "promoted", "no active version")
        result, evidence = _assess_revalidation(db, node, version, original, probes)
        require(result == "quarantined" and digest(_notice(node, version, evidence)) == digest(notice),
                "failure not reproduced")
        receipt = digest(["notice-review.v1", _binding(db), notice, evidence])
        return evidence, receipt

    def preview(db, root):
        try:
            evidence, receipt = compare(db)
        except (ValueError, PermissionError, KeyError, TypeError):
            return dict(status="HOLD", reason="notice_not_reproduced")
        return dict(status="MISMATCH", node=node, version=version, evidence=receipt,
                    failed_rows=[i+1 for i,_ in evidence["errors"]],
                    original_failed_rows=[i+1 for i,_ in evidence["original_errors"]],
                    conflicts=len(evidence["regressions"]), notice_digest=digest(notice))

    if approve is None:
        return _inspect(preview)
    require(type(approve) is str and len(approve) == 64, "review receipt required")
    checked = _inspect(preview)
    require(checked.get("status") == "MISMATCH" and checked.get("evidence") == approve, "refresh review")
    with registry() as db:
        evidence, receipt = compare(db)
        require(receipt == approve, "refresh review")
        evidence["reviewed_notice"] = digest(notice)
        _record_revalidation(db, node, version, "quarantined", evidence, started)
        return dict(status="QUARANTINED", node=node, version=version, conflicts=len(evidence["regressions"]))


def _counterexample(db, root, run, expected):
    """Reproduce a completed result against the exact active version."""
    from .storage import _directory, _file_info, _binding
    from .node import bounded
    fields(expected, "value")
    check(expected["value"])
    task, checksum = checked_spec(db, run)
    node, binding = contract(task)
    version = db.execute("SELECT version FROM active WHERE node=?", (node,)).fetchone()
    require(version, "no active calculation")
    body = read(db, node, version[0])
    require(body["binding"] == binding and body["effect"] == "pure"
            and body["family"] == FAMILY and body["evaluator"] == EVALUATOR
            and body["policy"] == POLICY, "expression scope")
    seq = activation(db, body)
    rows = db.execute("SELECT seq,state,detail FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 2",
                      (run,)).fetchall()
    require([r[1] for r in rows] == ["COMPLETED", "EVALUATING"], "completed calculation required")
    metrics = parse(rows[1][2])
    route = metrics.get("route")
    require(route in ("L2", "L0") and metrics["node"] == node and metrics["version"] == version[0]
            and metrics["binding"] == digest(binding) and metrics["digest"] == digest(body)
            and metrics["activation"] == seq, "stale result")
    observed = {"value": Program(body["plan"]["expression"]).run(task["case"])}
    key = digest(observed)
    require(parse(rows[0][2])["artifact"] == key, "cannot reproduce result")
    if route == "L0":
        require(metrics["reuse"]["artifact"] == key and
                _prior(db, metrics["reuse"]["source"], task, body, seq) == key, "source mismatch")
    folder = root / "objects"
    _directory(folder)
    _file_info(folder / key)
    require(bounded(folder / key, 1048576) == canonical(observed).encode(), "damaged object")
    info = dict(node=node, version=version[0], activation=seq, route=route)
    if digest(expected) == key:
        return dict(status="MATCH", **info)
    case = digest(task["case"])
    pair = digest([task["case"], expected["value"]])
    require(regressions(db, node).get(case, pair) == pair, "conflicting counterexample")
    proof = digest(["wrong-result.v1", _binding(db), run, rows[0][0], checksum, key,
                    digest(body), seq, pair])
    return dict(status="MISMATCH", evidence=proof, input_digest=case, pair_digest=pair,
                version_digest=digest(body), observed_digest=key, **info)


def counterexample(run, expected, *, approve=None):
    """Offer a read-only comparison before a separately approved quarantine."""
    from .audit import _inspect, _run_id
    from pathlib import Path
    require(_run_id(run), "invalid run")
    if approve is None:
        return _inspect(lambda db, root: _counterexample(db, root, run, expected))
    require(type(approve) is str and len(approve) == 64, "invalid evidence")
    started = time.perf_counter_ns()
    with registry() as db:
        info = _counterexample(db, Path(".axi"), run, expected)
        require(info["status"] == "MISMATCH" and info["evidence"] == approve, "refresh comparison")
        name, version = info["node"], info["version"]
        evidence = dict(action="operator_counterexample", checker=EVALUATOR,
                        previous_activation=info["activation"], version_digest=info["version_digest"],
                        route=info["route"], source_digest=digest(run), observed_digest=info["observed_digest"],
                        regressions={info["input_digest"]:info["pair_digest"]})
        db.execute("DELETE FROM active WHERE node=? AND version=?", (name, version))
        timed_event(db, name, version, "quarantined", evidence, started=started)
        return dict(status="QUARANTINED", node=name, version=version, input_digest=info["input_digest"])


def corrected_probes(db, body, probes, corrections):
    """Reconstruct required cases only from local originals plus explicit answer files."""
    require(type(probes) is list and len(probes) + len(corrections) <= 512, "check count")
    required = regressions(db, body["node"])
    result = list(probes)
    for run, expected in corrections:
        fields(expected, "value")
        check(expected["value"])
        task, _ = checked_spec(db, run)
        name, binding = contract(task)
        require(name == body["node"] and body["binding"] == binding, "wrong contract")
        pair = [task["case"], expected["value"]]
        require(required.get(digest(task["case"])) == digest(pair), "unrecognized correction")
        result.append(pair)
    return result


def _mutations(expression):
    """One edit per tree, no evaluation or parsing of example outputs as code."""
    import ast
    import copy
    root = Program(expression).root
    seen = {ast.dump(root)}
    edits = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Lt: ast.LtE, ast.LtE: ast.Lt,
             ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
    for node in ast.walk(root):
        choices = []
        if isinstance(node, ast.IfExp):
            choices = [("keep_true", node.body), ("keep_false", node.orelse)]
        elif isinstance(node, ast.BinOp):
            for op in (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod):
                if type(node.op) is not op:
                    choices.append((op.__name__, ast.BinOp(node.left, op(), node.right)))
        elif isinstance(node, ast.Compare):
            for i, old in enumerate(node.ops):
                if type(old) in edits:
                    ops = list(node.ops)
                    ops[i] = edits[type(old)]()
                    choices.append((type(ops[i]).__name__, ast.Compare(node.left, ops, node.comparators)))
        elif isinstance(node, ast.Call) and node.func.id in ("min", "max"):
            change = "max" if node.func.id == "min" else "min"
            choices = [(change, ast.Call(ast.Name(change, ast.Load()), node.args, []))]
        for name, replacement in choices:
            tree = copy.deepcopy(root, {id(node): replacement})
            token = ast.dump(tree)
            if token not in seen:
                seen.add(token)
                yield name, ast.unparse(tree)


class _RepairInputError(Exception):
    """Expected caller error, separate from a damaged ledger."""


def _repair_context(db, node, version, original, corrections, failed_checks):
    from .storage import _binding
    body = read(db, node, version)
    require(body["family"] == FAMILY and body["effect"] == "pure"
            and body["policy"] == POLICY and body["evaluator"] == EVALUATOR
            and state(db, node, version) == "quarantined", "quarantined transform required")
    require(not db.execute("SELECT 1 FROM active WHERE node=?", (node,)).fetchone(),
            "an active version exists")
    row = db.execute("SELECT evidence FROM changes WHERE node=? AND version=? AND action='validated'",
                     (node, version)).fetchone()
    require(row and type(original) is list and 3 <= len(original) <= 48, "validated baseline required")
    evidence = parse(row[0])
    require(evidence["version_digest"] == digest(body) and evidence["suite_digest"] == digest(original)
            and evidence["checker"] == EVALUATOR, "original suite mismatch")
    source, checksum = checked_spec(db, body["source_run"])
    require(contract(source) == (node, body["binding"]), "source contract")
    last = db.execute("SELECT state,detail FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 1",
                      (body["source_run"],)).fetchone()
    require(last and last[0] == "COMPLETED", "source unavailable")
    output = parse(last[1])["artifact"]
    raw = db.execute("SELECT evidence FROM changes WHERE node=? AND version=? "
                     "AND action='quarantined' ORDER BY seq DESC LIMIT 1", (node, version)).fetchone()
    failure = parse(raw[0])
    if failure.get("action") == "revalidate":
        if corrections or type(failed_checks) is not list:
            raise _RepairInputError("failed_checks_required")
        if len(failed_checks) + len(original) > 48:
            raise _RepairInputError("repair_suite_limit")
        require(failure["checker"] == EVALUATOR and failure["version_digest"] == digest(body)
                and failure["original_digest"] == evidence["suite_digest"], "revalidation history")
        if failure["suite_digest"] != digest(failed_checks) or failure["n"] != len(failed_checks):
            raise _RepairInputError("failed_checks_mismatch")
        cases = original + failed_checks
    else:
        if failed_checks is not None:
            raise _RepairInputError("unexpected_failed_checks")
        cases = corrected_probes(db, body, original, corrections)
    require(len(cases) <= 48, "repair suite limit")
    pairs = {digest(x): digest([x,y]) for x,y in cases}
    required = regressions(db, node)
    require(len(pairs) == len(cases) and required and required.items() <= pairs.items(),
            "all registered counterexamples required")
    latest = db.execute("SELECT max(seq) FROM changes WHERE node=?", (node,)).fetchone()[0]
    excluded = set(body.get("synthesis", {}).get("excluded", []))
    excluded.update(body.get("induction", {}).get("pairs", {}))
    for (raw,) in db.execute("SELECT evidence FROM changes WHERE node=? AND version=? AND action='promoted'",
                             (node, version)):
        excluded.update(parse(raw).get("new_inputs", []))
    stamp = digest(["repair.v2", _binding(db), latest, digest(body), checksum, output, pairs, sorted(excluded)])
    return body, source["case"], output, cases, pairs, sorted(excluded), stamp


def _search_repairs(db, node, version, original, corrections, failed_checks):
    start = time.perf_counter_ns()
    body, source, output, cases, pairs, excluded, stamp = _repair_context(
        db, node, version, original, corrections, failed_checks)
    if "band" in body.get("induction", {}):
        return dict(status="HOLD", reason="reteach_band", model_calls=0)
    expression = body["plan"]["expression"]
    baseline = Program(expression)
    require(digest({"value": baseline.run(source)}) == output, "source not reproducible")
    passed, errors = score(baseline, cases)
    require(errors, "no reproducible failure")
    tested = []
    winners = []
    truncated = False
    for edit, proposal in _mutations(expression):
        if len(tested) == 32:
            truncated = True
            break
        item = dict(edit=edit, sha256=digest(proposal), passed=0, source_match=False)
        tested.append(item)
        try:
            candidate = Program(proposal)
            ceiling = body.get("induction", {}).get("ceiling")
            if ceiling is not None and not _cap_coverage(proposal, ceiling, cases):
                continue
            item["source_match"] = digest({"value": candidate.run(source)}) == output
            item["passed"], failed = score(candidate, cases)
            if item["source_match"] and not failed:
                winners.append(proposal)
        except ERRORS:
            item["error"] = "invalid_candidate"
    stats = dict(baseline=passed, total=len(cases), candidates=tested, eligible=len(winners),
                 model_calls=0, search_ns=time.perf_counter_ns()-start)
    if truncated or len(winners) != 1:
        return dict(status="HOLD", reason="limit" if truncated else "ambiguous" if winners else "no_fit", **stats)
    proposal = winners[0]
    return dict(status="PROPOSED", expression=proposal, evidence=digest([stamp, proposal]), **stats)


def repair(node, version, original, corrections=(), *, failed_checks=None, approve=None):
    from .audit import _inspect
    started = time.perf_counter_ns()
    def preview(db, root):
        try:
            return _search_repairs(db, node, version, original, corrections, failed_checks)
        except _RepairInputError as exc:
            return dict(status="HOLD", reason=str(exc))

    proposal = _inspect(preview)
    if approve is None or proposal["status"] != "PROPOSED":
        return proposal
    require(proposal["evidence"] == approve, "proposal changed")
    with registry() as db:
        try:
            old, _, _, _, pairs, excluded, stamp = _repair_context(
                db, node, version, original, corrections, failed_checks)
        except _RepairInputError as exc:
            raise ValueError("repair state changed") from exc
        text = proposal["expression"]
        require(digest([stamp, text]) == approve, "repair state changed")
        number = db.execute("SELECT max(version)+1 FROM versions WHERE node=?", (node,)).fetchone()[0]
        body = dict(old, version=number, plan={"expression":text}, origin="local-single-edit.v1",
                    synthesis=dict(parent=version, parent_digest=digest(old), pairs=pairs, excluded=excluded))
        body.pop("recovery", None)
        db.execute("INSERT INTO versions VALUES(?,?,?,?)", (node, number, canonical(body), digest(body)))
        timed_event(db, node, number, "draft", dict(action="repair", proof=approve,
                    candidate_count=len(proposal["candidates"]), search_ns=proposal["search_ns"]), started=started)
        return dict(status="DRAFT", node=node, version=number, parent=version, checks=len(pairs))

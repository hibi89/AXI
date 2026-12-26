"""Immutable settlement experiences, independent evidence and transactional activation."""
from contextlib import contextmanager
from time import perf_counter_ns

from .backend import apply
from .evaluate import grade
from .storage import ledger, report
from .task import canonical, digest, label, parse, require


@contextmanager
def registry():
    with ledger() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS versions(
            node TEXT, version INTEGER, body TEXT NOT NULL, hash TEXT NOT NULL,
            PRIMARY KEY(node,version))""")
        db.execute("""CREATE TABLE IF NOT EXISTS changes(
            seq INTEGER PRIMARY KEY, node TEXT, version INTEGER, action TEXT,
            evidence TEXT NOT NULL, at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(node,version) REFERENCES versions(node,version))""")
        db.execute("""CREATE TABLE IF NOT EXISTS active(
            node TEXT PRIMARY KEY, version INTEGER,
            FOREIGN KEY(node,version) REFERENCES versions(node,version))""")
        for table in ("versions", "changes"):
            for op in ("DELETE", "UPDATE"):
                db.execute(f"""CREATE TRIGGER IF NOT EXISTS lock_{table}_{op}
                    BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT,'immutable'); END""")
        yield db


def timed_event(db, node, version, action, evidence, *, started):
    if started is not None:
        evidence = dict(evidence, operation_ns=perf_counter_ns() - started)
    event(db, node, version, action, evidence)


def event(db, node, version, action, evidence):
    db.execute("INSERT INTO changes(node,version,action,evidence) VALUES(?,?,?,?)",
               (node, version, action, canonical(evidence)))


def read(db, node, version):
    row = db.execute("SELECT body,hash FROM versions WHERE node=? AND version=?",
                     (node, version)).fetchone()
    require(row, "unknown version")
    body = parse(row[0])
    require(digest(body) == row[1], "version digest")
    return body


def state(db, node, version):
    row = db.execute("SELECT action FROM changes WHERE node=? AND version=? ORDER BY seq DESC LIMIT 1",
                     (node, version)).fetchone()
    require(row, "no state")
    return row[0]


def extract(run, strategy="split.v1"):
    started = perf_counter_ns()
    require(strategy in ("split.v1", "compact.v2"), "unknown strategy")
    trace = report(run)["events"]
    require(trace[-1]["state"] == "COMPLETED" and trace[-2]["state"] == "EVALUATING", "no success")
    with registry() as db:
        spec = parse(db.execute("SELECT spec FROM tasks WHERE id=?", (run,)).fetchone()[0])
        require(digest(spec) == trace[0]["detail"]["task_digest"]
                and spec["family"] in ("backend.settlement", "backend.transform"), "incompatible source")
        if spec["family"] == "backend.transform":
            from .transform import draft
            require(strategy == "split.v1", "invalid strategy for transformation")
            return draft(db, spec, trace, run, started=started)
        plan = trace[-2]["detail"]["plan"]
        from .assets import materialize
        prepared, asset_lock = materialize(db, spec)
        require(trace[-2]["detail"].get("asset_lock") == asset_lock, "source binding changed")
        case = prepared["case"]
        output = apply(case, plan)
        require(digest(output) == trace[-1]["detail"]["artifact"] and grade(case, output)["correct"],
                "unverified source")
        # Never retain rows, objectives, arbitrary labels, user paths or free-form model text.
        node = "settlement." + case["identity"]
        version = db.execute("SELECT coalesce(max(version),0)+1 FROM versions WHERE node=?",
                             (node,)).fetchone()[0]
        body = dict(node=node, version=version, strategy=strategy, name="백엔드.axnode", family=spec["family"],
                    identity=case["identity"], conflict="hold", evaluator="settlement.v1",
                    policy="synthetic-v1", plan=plan, source_run=run, effect="pure")
        db.execute("INSERT INTO versions VALUES(?,?,?,?)", (node, version, canonical(body), digest(body)))
        timed_event(db, node, version, "draft", {"trace": digest(trace)}, started=started)
        return body


def verify(node, version, probes=None, *, corrections=()):
    started = perf_counter_ns()
    with registry() as db:
        body = read(db, node, version)
        require(state(db, node, version) == "draft", "not draft")
        if body["family"] == "backend.transform":
            from .transform import verify as validate_transform, corrected_probes
            if corrections:
                probes = corrected_probes(db, body, probes, corrections)
            return validate_transform(db, body, probes, started=started)
        require(probes is None and not corrections, "unexpected checks")
        from .graph import evaluate
        checks = []
        for vendor, amount in (("X", 37), ("X", 39), ("Y", 37), ("Y", 39)):
            case = dict(identity=body["identity"], conflict="hold",
                        rows=[dict(vendor="X", receipt="ref", cents=37),
                              dict(vendor=vendor, receipt="ref", cents=amount)])
            result = evaluate(case, body["plan"], body.get("strategy", "split.v1"))
            checks.append(grade(case, result)["correct"])
        negative = dict(case, identity="receipt" if body["identity"] != "receipt" else "vendor_receipt")
        try:
            evaluate(negative, body["plan"], body.get("strategy", "split.v1"))
        except ValueError:
            checks.append(True)
        else:
            checks.append(False)
        action = "validated" if all(checks) else "quarantined"
        timed_event(db, node, version, action, dict(checks=checks, checker="settlement-exact.v1"), started=started)
        return {"state": action, "checks": checks}


def change(node, version, action, reason):
    started = perf_counter_ns()
    label(reason)
    with registry() as db:
        body = read(db, node, version)
        current = db.execute("SELECT version FROM active WHERE node=?", (node,)).fetchone()
        previous = current[0] if current else None
        status = state(db, node, version)
        if action == "revoke":
            require(status != "revoked", "already revoked")
            db.execute("DELETE FROM active WHERE node=? AND version=?", (node, version))
            target = "revoked"
        else:
            require((action == "promote" and status == "validated")
                    or (action == "rollback" and status == "retired"), "not eligible")
            if body["family"] == "backend.transform":
                from .transform import require_regressions
                require_regressions(db, node, version)
            if current:
                event(db, node, previous, "retired", {"replacement": version})
            db.execute("INSERT INTO active VALUES(?,?) ON CONFLICT(node) DO UPDATE SET version=excluded.version",
                       (node, version))
            target = "promoted"
        timed_event(db, node, version, target, dict(reason_digest=digest(reason), previous=previous,
                                              action=action, authority="local-operator"), started=started)
        return {"node": node, "version": version, "state": target, "previous": previous}


def _fold(term):
    import unicodedata
    return " ".join(unicodedata.normalize("NFC",term).casefold().split())


def _lookup_terms(body,status):
    """Only registered metadata, never free-form tasks, examples or model output."""
    family = body["family"]
    aliases = {"백엔드","backend"}
    tags = {status, family}
    states = {"draft":"초안","validated":"검증","promoted":"승격","retired":"퇴역",
              "revoked":"철회","quarantined":"격리"}
    if status in states:
        tags.add(states[status])
    if family=="backend.settlement":
        aliases.update(("정산","settlement"))
        tags.update((body["identity"],body["strategy"]))
    elif family=="backend.transform":
        aliases.update(("계산식","변환","transform"))
        schema = body["binding"]["schema"]
        tags.update(schema)
        tags.update(schema.values())
        if "induction" in body:
            tags.update(("axzero","예제",body["induction"]["grammar"]))
            if "band" in body["induction"]:
                tags.update(("구간", "차감", "band"))
            if "ceiling" in body["induction"]:
                tags.update(("상한","ceiling"))
    return aliases, {_fold(v) for v in tags}


def _rank(query,body,status):
    if not query:
        return 0
    node, name = _fold(body["node"]), _fold(body["name"])
    if query == node:
        return 0
    if query == name:
        return 1
    aliases, tags = _lookup_terms(body,status)
    if query in aliases:
        return 2
    if set(query.split()) <= aliases | tags | {node,name}:
        return 3
    if query in node or query in name:
        return 4
    return None


def _search(term, *, compact):
    """Read the latest action and body together. Keep sparse selections small."""
    query = _fold(term)
    with registry() as db:
        rows = db.execute("""
            WITH latest AS (
                SELECT node, version, max(seq) AS seq
                FROM changes GROUP BY node, version
            )
            SELECT v.node,v.version,v.body,v.hash,c.action
            FROM versions AS v
            LEFT JOIN latest AS l ON l.node=v.node AND l.version=v.version
            LEFT JOIN changes AS c ON c.seq=l.seq
            ORDER BY v.node,v.version""")
        results = []
        for node, version, raw, checksum, status in rows:
            body = parse(raw)
            require(digest(body) == checksum, "version digest")
            require(body["node"] == node and type(body["version"]) is int
                    and body["version"] == version, "version identity")
            require(status is not None, "no state")
            rank = _rank(query,body,status)
            if rank is None:
                continue
            if compact:
                body = {key:body[key] for key in ("node","name","version","family")}
            results.append((rank,dict(body, status=status, sha256=checksum)))
        results.sort(key=lambda row: row[0])
        return [item for _,item in results]


def search(term):
    return _search(term, compact=False)


def discover(term):
    """A choice list only. No authority to invoke or activate any candidate."""
    hits = _search(term, compact=True)
    status = "CHOOSE" if len(hits)>1 else "FOUND" if hits else "NO_MATCH"
    return dict(status=status, count=len(hits), candidates=hits)


def source_mismatch(db, body, task):
    """Share source contract checks between preflight and execution."""
    from .storage import checked_spec
    source, _ = checked_spec(db, body["source_run"])
    if task["family"] != "backend.settlement" and task["environment_fingerprint"] != source["environment_fingerprint"]:
        return "environment_changed"
    if task["output_schema"] != source["output_schema"]:
        return "output_changed"
    return None


def assess(node, version, checksum, task):
    """Compare a selected local version to an input contract, without invoking its plan."""
    import sqlite3
    from .assets import materialize
    from .audit import _inspect
    from .backend import check_contract
    from .node import _approval_history
    from .storage import RouteHold
    from .task import validate
    from .transform import _lookup, contract, require_regressions

    def hold(reason):
        return dict(status="HOLD", reason=reason, execution="NOT_RUN", model_calls=0)

    try:
        validate(task)
    except (ValueError,TypeError,KeyError,RecursionError):
        return hold("invalid_spec")
    if task["approved_capabilities"] != ["scratch-write"]:
        return hold("write_grant_missing")
    if not (type(node) is str and type(version) is int and 0 < version < 2**63 and type(checksum) is str):
        return hold("invalid_selection")

    def probe(db, root):
        try:
            body = read(db,node,version)
        except ValueError:
            return hold("unknown_or_damaged_version")
        if digest(body) != checksum or body["node"] != node or body["version"] != version:
            return hold("selection_changed")
        if body["family"] != task["family"]:
            return hold("family_changed")
        if state(db,node,version)!="promoted" or db.execute(
                "SELECT version FROM active WHERE node=?", (node,)).fetchone()!=(version,):
            return hold("not_active")
        epoch = _approval_history(db,body)
        mismatch = source_mismatch(db,body,task)
        if mismatch:
            return hold(mismatch)
        if task["family"]=="backend.transform":
            expected,binding = contract(task)
            if expected!=node or binding!=body["binding"]:
                return hold("contract_changed")
            require_regressions(db,node,version)
            try:
                selected,current,hit = _lookup(db,task,True)
            except RouteHold:
                return hold("outside_example_scope")
            require(current==epoch and selected==body, "active version changed")
            route = "L0" if hit is not None else "L2"
            dependency = None
        elif task["family"]=="backend.settlement":
            try:
                prepared,lock = materialize(db,task)
            except (ValueError,PermissionError,sqlite3.DatabaseError,KeyError):
                return hold("dependency_unavailable")
            check_contract(prepared)
            if _route(db,prepared)!=body:
                return hold("contract_changed")
            dependency = digest(lock) if lock is not None else None
            # The automatic settlement path uses its own deterministic plan.
            route = "L1"
        else:
            return hold("unsupported_family")
        from .storage import checked_spec
        source, _ = checked_spec(db, body["source_run"])
        environment = "same" if source["environment_fingerprint"] == task["environment_fingerprint"] else "changed"
        return dict(status="COMPATIBLE", environment=environment, node=node, version=version, sha256=checksum, activation=epoch,
                    task_digest=digest(task), dependency=dependency, auto_route=route,
                    execution="NOT_RUN", semantic_check=False, model_calls=0)

    try:
        result = _inspect(probe)
    except (OSError,ValueError,sqlite3.DatabaseError,RecursionError,OverflowError):
        return hold("workspace_unavailable")
    return result if "execution" in result else hold("evidence_unavailable")


def route(task):
    with registry() as db:
        return _route(db, task)


def _route(db, task):
    node = "settlement." + task["case"]["identity"]
    row = db.execute("SELECT version FROM active WHERE node=?", (node,)).fetchone()
    if row is None:
        return None
    body = read(db, node, row[0])
    require(state(db, node, row[0]) == "promoted", "inactive")
    if (body["family"] != task["family"] or body["evaluator"] != task["evaluator_version"]
            or body["conflict"] != task["case"]["conflict"] or body["policy"] != "synthetic-v1"):
        return None
    mismatch = source_mismatch(db, body, task)
    if mismatch:
        from .storage import PackageHold
        raise PackageHold(mismatch)
    return body


def details(node, version):
    """Separate the source from successful uses of this exact version."""
    with registry() as db:
        body = read(db, node, version)
        checksum = digest(body)
        history = db.execute("SELECT action,at,evidence FROM changes WHERE node=? AND version=? "
                             "ORDER BY seq DESC", (node, version))
        events = [dict(action=a, utc=t, evidence=parse(e)) for a, t, e in history]
        costs = {"source": None, "uses": 0, "holds": 0, "steps_reused": 0, "results_reused": 0}
        # NULL denotes incomplete historical coverage, including missing token counters.
        totals = dict(solve_ns=0, attempt_ns=0, calls=0, prompt_tokens=0, eval_tokens=0)
        db.execute("CREATE INDEX IF NOT EXISTS receipt_run_seq ON receipts(id,seq)")
        rows = db.execute("""
            SELECT e.id, e.detail, f.state, f.detail FROM receipts e
            JOIN receipts f ON f.id=e.id AND f.seq=(
                SELECT MIN(n.seq) FROM receipts n WHERE n.id=e.id AND n.seq>e.seq)
            WHERE e.state='EVALUATING' AND f.state IN ('COMPLETED','HOLD')
        """)
        for run, raw, outcome, final in rows:
            metrics = parse(raw)
            ref = metrics.get("lock", metrics)
            source = run == body["source_run"]
            if not source and (metrics.get("route") not in ("AXNODE", "L2", "L0")
                               or ref.get("node") != node or ref.get("version") != version
                               or ref.get("source_sha256", ref.get("digest")) != checksum):
                continue
            calls = metrics.get("model_calls")
            usage = metrics.get("usage", [])
            row = dict(solve_ns=metrics.get("solve_ns"), attempt_ns=parse(final).get("attempt_ns"),
                       calls=calls)
            for key in ("prompt_tokens", "eval_tokens"):
                values = [call.get(key) for call in usage]
                row[key] = sum(values) if len(values) == calls and all(
                    type(v) is int and v >= 0 for v in values) else None
            if source:
                costs["source"] = row
                continue
            costs["uses"] += 1
            costs["results_reused"] += int(metrics.get("route") == "L0")
            costs["holds"] += int(outcome == "HOLD")
            costs["steps_reused"] += sum(bool(s.get("reused_run")) for s in metrics.get("steps", []))
            for key, value in row.items():
                totals[key] = None if value is None or totals[key] is None else totals[key] + value
        costs["use_totals"] = totals
        costs["lifecycle"] = lifecycle(body, events, costs)
        return dict(version=dict(body, status=state(db, node, version), sha256=checksum),
                    costs=costs, events=events)


def lifecycle(body, events, costs):
    """Account only for covered intervals. Retirement belongs to the replacing action."""
    actions = [e for e in reversed(events) if e["action"] != "retired"]
    spans = [e["evidence"].get("operation_ns") for e in actions]
    source = (costs["source"] or {}).get("attempt_ns")
    uses = costs["use_totals"]["attempt_ns"]

    def measured(parts):
        return sum(parts) if parts and all(type(v) is int and v >= 0 for v in parts) else None

    setup = None
    for i, item in enumerate(actions):
        if item["action"] == "promoted":
            if [e["action"] for e in actions[:i]] == ["draft", "validated"]:
                setup = measured([source, *spans[:i+1]])
            break
    registry_ns = measured(spans)
    return dict(source_run=body["source_run"], version_bytes=len(canonical(body).encode()),
                registry_ns=registry_ns, first_activation_ns=setup,
                accounted_ns=measured([source, registry_ns, uses]),
                missing_operations=sum(v is None for v in spans),
                scope="source and finished uses to receipt boundary plus pre-event registry work")

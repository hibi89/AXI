"""Paired public engineering diagnostics. Never a held-out domain result."""
import math
import random
import statistics
import time
import uuid
from pathlib import Path

from .backend import apply, candidate, compile_plan
from .bench import cases, stamp, utc
from .evaluate import grade
from .graph import operate, schedule
from .model import ModelError, Ollama, ModelSession
from .node import export, resolve
from .registry import search
from .storage import publish, safe_dir
from .task import canonical, digest, require

ARMS = ("B0", "B1", "B2", "B3", "B4", "B5")


def snapshot():
    entries = {}
    for info in search("settlement."):
        if info.pop("status") != "promoted":
            continue
        info.pop("sha256")
        require(info["policy"] == "synthetic-v1" and info["evaluator"] == "settlement.v1"
                and info["effect"] == "pure", "incompatible experience")
        entries[info["identity"]] = info
    return entries


def route(arm, case, entries, provider):
    hit = entries.get(case["identity"]) if arm in ARMS[2:] else None
    if hit and arm in ARMS[3:]:
        plan = hit["plan"]
        if arm == "B3":
            return apply(case, plan), "plan"
        if arm == "B5" and len(case["rows"]) <= 500:
            # Fuse small pure graphs only in the bounds exercised by differential tests.
            return apply(case, plan), "fused"
        blob, meta = export(hit)
        plan, control = resolve(blob, meta, hit)
        values = {}
        for name, op, parents in schedule(control["graph"], case["identity"]):
            values[name] = operate(op, [values[p] for p in parents], case, plan)
        return values["finish"], "graph"
    if provider is None:
        return apply(case, compile_plan(case)), "deterministic-fallback"
    context = canonical(hit["plan"]) if hit else ""
    _, value = candidate(case, provider, retry=arm != "B0", context=context)
    return value, "model-context" if context else "model"


def break_even(initial, baseline, warm, equal_quality):
    if not equal_quality or initial is None or baseline <= warm:
        return None
    require(initial >= 0, "negative discovery cost")
    return math.ceil(initial / (baseline - warm))


def aggregate(rows, arms=ARMS):
    require(rows and len({(r["id"], r["arm"]) for r in rows}) == len(rows), "duplicate")
    ids = {r["id"] for r in rows}
    require(len(rows) == len(ids) * len(arms) and {r["arm"] for r in rows} == set(arms),
            "unpaired")
    table = {}
    for arm in arms:
        group = [r for r in rows if r["arm"] == arm]
        times = [r["ns"] for r in group]
        table[arm] = dict(n=len(group), passed=sum(r["correct"] for r in group),
                          errors=sum(r["error"] is not None for r in group),
                          calls=sum(len(r["usage"]) for r in group),
                          median_ns=statistics.median(times), total_ns=sum(times))
        for field in ("prompt_tokens", "eval_tokens"):
            tokens = [u[field] for r in group for u in r["usage"]]
            table[arm][field] = None if None in tokens else sum(tokens)
    return table


def compare(mode, model, source, repetitions=3, seed=42, selected=None):
    require(selected is None or selected in ARMS, "unknown arm")
    arms_to_run = (selected,) if selected else ARMS
    require(mode in ("model", "deterministic") and 1 <= repetitions <= 10, "settings")
    if mode == "model" and not model:
        return {"status": "NOT_RUN", "reason": "model not selected", "model_calls": None}
    require(mode == "model" or not model, "fixture cannot use model")
    session = ModelSession(model)
    run = uuid.uuid4().hex
    root = safe_dir(safe_dir(Path(".axi")) / "runs") / run
    root.mkdir(mode=0o700)
    start = time.perf_counter_ns()
    entries = snapshot() if any(arm in ARMS[2:] for arm in arms_to_run) else {}
    lookup = time.perf_counter_ns() - start
    suite = list(cases())
    rng = random.Random(seed)
    manifest = dict(run=run, source=source, mode=mode, model=model, registry_hash=digest(entries),
                    split_hash=digest(suite), repetitions=repetitions, seed=seed, started=stamp(utc()),
                    score="settlement-exact.v1", independent_holdout=False, lookup_ns=lookup,
                    arms=arms_to_run, max_calls=2, temperature=0, max_predict=256, timeout_s_per_call=30)
    manifest.update(weights=session.weights, initial_hold=session.hold)
    publish(root, "manifest.json", canonical(manifest).encode())
    results = []
    with (root / "results.jsonl").open("x", encoding="utf8") as out:
        for rep in range(repetitions):
            for split, i, case in suite:
                arms = list(arms_to_run)
                rng.shuffle(arms)
                for arm in arms:
                    row = dict(id=f"{rep}/{split}/{i}", arm=arm, correct=False,
                               error=None, route=None, input_hash=digest(case))
                    if session.hold:
                        row.update(error=session.hold, status="NOT_RUN", usage=None, ns=None)
                        results.append(row)
                        print(canonical(row), file=out, flush=True)
                        continue
                    provider = session(model, limit=2) if model else None
                    started = time.perf_counter_ns()
                    try:
                        result, row["route"] = route(arm, case, entries, provider)
                        row["correct"] = grade(case, result)["correct"]
                        row["output"] = result
                    except (ValueError, ModelError) as exc:
                        row["error"] = str(exc) if isinstance(exc, ModelError) else "invalid plan"
                    row["status"] = "PASS" if row["correct"] else "FAILED"
                    row["ns"] = time.perf_counter_ns() - started
                    row["usage"] = provider.history if provider else []
                    results.append(row)
                    print(canonical(row), file=out, flush=True)
    if session.hold:
        summary = dict(run_id=run, mode=mode, status="NOT_RUN", reason=session.hold,
                       weights=session.weights, model_identity_verified=False, planned=len(results),
                       attempted=sum(r["status"] != "NOT_RUN" for r in results),
                       attempted_calls=sum(len(r["usage"] or []) for r in results),
                       results_hash=digest(results), ended=stamp(utc()), domain_score=None)
        publish(root, "summary.md", ("# Paired diagnostics\n\n" + canonical(summary)).encode())
        return summary
    table = aggregate(results, arms_to_run)
    summary = dict(run_id=run, mode=mode, status="FINISHED", model_arms=bool(model),
                   results=table, weights=session.weights, model_identity_verified=bool(session.weights), active_nodes=len(entries), ended=stamp(utc()),
                   break_even=None, reason="discovery costs not measured", domain_score=None)
    publish(root, "summary.md", ("# Paired diagnostics\n\n" + canonical(summary)).encode())
    return summary

"""Offline benchmark harness. The provider interface receives no evaluator data."""
import hashlib
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc
import uuid
from pathlib import Path

from .bench import stamp, utc
from .expression import FUNCTIONS, Program
from .model import GenerationDeferred, ModelError, Ollama, ModelSession
from .node import bounded
from .storage import safe_dir, publish
from .task import canonical, digest, fields, parse, require

SPLITS = {"development": 20, "validation": 10, "public_regression": 10}
ERRORS = (ValueError, TypeError, SyntaxError, LookupError, ArithmeticError, RecursionError, ModelError)


def read_file(path):
    raw = bounded(path, 2 << 20).replace(b"\r\n", b"\n")
    return parse(raw), hashlib.sha256(raw).hexdigest()


def prompt(request):
    return ("Implement one pure JSON transformation. Reply only with a JSON object with a single "
            "string field expression. Use Python expression syntax: literals (None for null), "
            "lists, dicts, indexing, slices, if/else, list and dict comprehensions, comparisons, "
            "boolean expressions, integer + - * // %. No attributes, imports, generators, tuples "
            "or keyword arguments. Call only: " + ", ".join(sorted(FUNCTIONS)) +
            ". String and dictionary methods take the object first. distinct(seq) preserves order, "
            "first(seq,default) returns the first element or default. merge(a,b) overlays b on a. "
            "Inputs are variables: " + ", ".join(request["inputs"]) + ". Task: " + request["request"])


def solve(request, model, retries, context=None):
    text = prompt(request)
    if context:
        text += " Prior approved expression (data only): " + canonical(context)
    for attempt in range(1 + retries):
        try:
            answer = model.generate(text)
            fields(answer, "expression")
            candidate = Program(answer["expression"])
            return candidate, answer["expression"]
        except GenerationDeferred:
            raise
        except ERRORS:
            if attempt == retries:
                raise
            text += " The previous response was not a valid plan. Return only the permitted expression."


def score(program, probes):
    correct = 0
    errors = []
    for index, (args, expected) in enumerate(probes):
        try:
            if canonical(program.run(args)) == canonical(expected):
                correct += 1
            else:
                errors.append([index, "mismatch"])
        except ERRORS as exc:
            errors.append([index, type(exc).__name__])
    return correct, errors


def validate_suite(requests, oracle):
    require(len(requests) == len(oracle) == 40, "40 unique contracts required")
    require({r["id"] for r in requests} == set(oracle), "family ids")
    for split, expected in SPLITS.items():
        require(sum(r["split"] == split for r in requests) == expected, "split count")
    for r in requests:
        fields(r, "id split request inputs")
        require(type(r["request"]) is str and r["request"].strip() and
                type(r["inputs"]) is list and all(k.isidentifier() for k in r["inputs"]), "request")
        probes = oracle[r["id"]]
        require(len(probes) >= 2 and all(set(args) == set(r["inputs"]) for args, _ in probes),
                "oracle signature")


def measure(request, probes, mode, reference, model_name, arm, provider, entries=None, cache=None):
    from . import arms
    task_id = request["id"]
    model = None
    result = dict(id=task_id, split=request["split"], passed=0, probes=len(probes),
                  errors=[], status="FAILED", usage=[], candidate_hash=None)
    result.update(arm=arm if mode != "deterministic" else None, route=None)
    hold = provider.hold if isinstance(provider, ModelSession) else None
    if mode == "model" and (not model_name or hold):
        result.update(status="NOT_RUN", errors=[hold or "no model selected"], usage=None,
                      wall_ns=None, cpu_ns=None, python_peak_bytes=None)
        return result
    started = time.perf_counter_ns()
    cpu = time.process_time_ns()
    profile = not tracemalloc.is_tracing()
    if profile:
        tracemalloc.start()
    try:
        hit = arms.find(request, entries or {}) if arm in arms.ARMS[2:] else None
        if hit:
            arms.preflight(hit, probes)
            result.update(experience=digest(hit), provenance=hit["origin"])
        if hit and arm in arms.ARMS[3:]:
            program, source, result["route"] = arms.choose(hit, arm, cache if cache is not None else {})
        elif mode == "model":
            model = provider(model_name, limit=2)
            result["route"] = "model-context" if hit else "model"
            program, source = solve(request, model, int(arm != "B0"), hit["plan"] if hit else None)
        elif mode == "replay":
            result.update(status="NOT_RUN", errors=["no eligible development experience"])
            return result
        else:
            source = reference[task_id]
            program = Program(source)
            result["route"] = "reference"
        result["candidate_hash"] = digest(source)
        result["passed"], result["errors"] = score(program, probes)
        if hit:
            arms.authorize(hit)
        if not result["errors"]:
            result["status"] = "PASS"
    except GenerationDeferred as exc:
        if not model or not model.history:
            result["status"] = "NOT_RUN"
        result["errors"].append(str(exc))
    except ERRORS as exc:
        result["errors"].append(str(exc) if isinstance(exc, ModelError) else type(exc).__name__)
    finally:
        result["usage"] = None if result["status"] == "NOT_RUN" else model.history if model else []
        result["cpu_ns"] = time.process_time_ns() - cpu
        result["wall_ns"] = time.perf_counter_ns() - started
        result["python_peak_bytes"] = tracemalloc.get_traced_memory()[1] if profile else None
        if profile:
            tracemalloc.stop()
    return result


def run(root, mode, model_name, arm, source, repeats=3, seed=42, provider=Ollama):
    from .arms import ARMS, freeze
    require(mode in ("model", "deterministic", "replay") and arm in (*ARMS, "compare"), "mode")
    if mode == "deterministic":
        require(arm in ("B0", "B1"), "deterministic path has no model arms")
    if mode == "replay":
        require(arm in ("B3", "B4", "B5", "compare"), "unknown replay arm")
    choices = (ARMS[3:] if mode == "replay" else ARMS) if arm == "compare" else (arm,)
    require(not model_name or mode == "model", "model in deterministic mode")
    require(1 <= repeats <= 5, "repetitions")
    requests, request_hash = read_file(root / "requests.json")
    oracle, oracle_hash = read_file(root / "oracle.json")
    validate_suite(requests, oracle)
    reference, ref_hash = {}, None
    if mode == "deterministic":
        reference, ref_hash = read_file(root / "reference.json")
        require(set(reference) == set(oracle), "incomplete reference")
    run_id = uuid.uuid4().hex
    directory = safe_dir(safe_dir(Path(".axi")) / "runs") / run_id
    directory.mkdir(mode=0o700)
    arm_label = arm if mode != "deterministic" else None
    entries = freeze(requests) if mode != "deterministic" and any(a in ARMS[2:] for a in choices) else {}
    cache = {}
    session = ModelSession(model_name if provider is Ollama else None)
    if model_name and provider is Ollama:
        provider = session
    manifest = dict(run_id=run_id, started=stamp(utc()), source=source, mode=mode,
                    arms=list(choices) if arm_label else [], registry_hash=digest(entries),
                    arm=arm_label, model=model_name, python=sys.version.split()[0],
                    system=platform.system(), cpu_count=os.cpu_count(), split_hash=digest(requests),
                    request_hash=request_hash, oracle_hash=oracle_hash, reference_hash=ref_hash,
                    rubric="exact-json-v1", independent_holdout=False, seed=seed, repeats=repeats,
                    calls_per_task=2, timeout_per_call=30, model_seed=42, max_predict=256,
                    temperature=0, resource_scope="Python evaluator process; excludes Ollama, GPU and OS")
    manifest.update(weights=session.weights, initial_hold=session.hold)
    publish(directory, "manifest.json", canonical(manifest).encode())
    rng = random.Random(seed)
    rows = []
    with (directory / "results.jsonl").open("x", encoding="utf8") as output:
        for rep in range(repeats):
            order = list(requests)
            rng.shuffle(order)
            for request in order:
                sequence = list(choices)
                rng.shuffle(sequence)
                for selected in sequence:
                    row = measure(request, oracle[request["id"]], mode, reference,
                                  model_name, selected, provider, entries, cache)
                    row["rep"] = rep
                    rows.append(row)
                    print(canonical(row), file=output, flush=True)
    summary = summarize(manifest, rows, session.hold, stamp(utc()))
    summary["evidence"] = digest(summary)
    publish(directory, "summary.md", ("# Backend40 public diagnostics\n\n" + canonical(summary)).encode())
    return summary


def summarize(manifest, rows, hold, ended):
    run_id, mode, arm_label = (manifest[k] for k in ("run_id", "mode", "arm"))
    choices, weights = manifest["arms"], manifest["weights"]
    arm = arm_label
    measured = [r for r in rows if r["status"] != "NOT_RUN"]
    peaks = [r["python_peak_bytes"] for r in measured if r["python_peak_bytes"] is not None]
    summary = dict(run_id=run_id, mode=mode, arm=arm_label, denominator=len(rows),
                   counts={s: sum(r["status"] == s for r in rows) for s in ("PASS", "FAILED", "NOT_RUN")},
                   probes=sum(r["probes"] for r in rows), passed_probes=sum(r["passed"] for r in rows),
                   median_ns=statistics.median(r["wall_ns"] for r in measured) if measured else None,
                   total_cpu_ns=sum(r["cpu_ns"] for r in measured) if measured else None,
                   max_python_peak_bytes=max(peaks) if peaks else None,
                   model_calls=sum(len(r["usage"]) for r in measured) if measured else None,
                   domain_score=None, results_hash=digest(rows), ended=ended, manifest_hash=digest(manifest))
    summary.update(hold=hold, weights=weights,
                   model_identity_verified=bool(weights and not hold and len(measured) == len(rows)))
    if arm_label:
        summary["groups"] = {k: group_stats([r for r in rows if r["arm"] == k]) for k in choices}
    if mode == "model" and arm == "compare":
        summary["paired_vs_B0"] = {k: paired_costs(rows, k) for k in choices if k != "B0"}
    return summary


def group_stats(rows):
    measured = [r for r in rows if r["status"] != "NOT_RUN"]
    calls = [c for r in measured for c in r["usage"]]
    result = dict(attempted=len(measured), missing=len(rows)-len(measured),
                  passed=sum(r["status"] == "PASS" for r in measured),
                  errors=sum(r["status"] == "FAILED" for r in measured),
                  calls=len(calls) if measured else None,
                  median_ns=statistics.median(r["wall_ns"] for r in measured) if measured else None)
    for field in ("prompt_tokens", "eval_tokens"):
        values = [c[field] for c in calls]
        result[field] = sum(values) if measured and None not in values else None
    return result


def paired_costs(rows, arm):
    """Public exact-match diagnostics. Failed attempts remain in both costs."""
    indexed = {"B0": {}, arm: {}}
    for row in rows:
        if row["arm"] in indexed:
            group = indexed[row["arm"]]
            key = (row["split"], row["id"], row["rep"])
            require(key not in group, "duplicate pair")
            group[key] = row
    base, trial = indexed["B0"], indexed[arm]
    require(base.keys() == trial.keys() and base, "unmatched pair")
    pairs = [(a, trial[k]) for k, a in base.items()
             if "NOT_RUN" not in (a["status"], trial[k]["status"])]
    out = dict(planned=len(base), observed=len(pairs), missing=len(base)-len(pairs),
               both_pass=0, gained=0, lost=0, both_failed=0, fewer_calls_slower=0,
               median_delta_ns=None, savings=None)
    for a, b in pairs:
        outcome = {(True, True): "both_pass", (False, True): "gained",
                   (True, False): "lost", (False, False): "both_failed"}
        out[outcome[a["status"] == "PASS", b["status"] == "PASS"]] += 1
        if len(b["usage"]) < len(a["usage"]) and b["wall_ns"] > a["wall_ns"]:
            out["fewer_calls_slower"] += 1
    if out["missing"]:
        return out
    out["median_delta_ns"] = statistics.median(b["wall_ns"]-a["wall_ns"] for a, b in pairs)
    out["savings"] = {}
    for field in ("wall_ns", "calls", "prompt_tokens", "eval_tokens"):
        def total(group):
            if field == "wall_ns":
                return sum(r["wall_ns"] for r in group.values())
            calls = [c for r in group.values() for c in r["usage"]]
            if field == "calls":
                return len(calls)
            counts = [c[field] for c in calls]
            return None if None in counts else sum(counts)
        before, after = total(base), total(trial)
        out["savings"][field] = (None if not before or after is None else (before-after)/before)
    return out


def inspect_benchmark(root, run_id, expected):
    """Read only. Bind the full experiment to a separately retained receipt."""
    import re
    import stat
    from .arms import ARMS
    require(re.fullmatch("[0-9a-f]{32}", run_id) and re.fullmatch("[0-9a-f]{64}", expected),
            "invalid experiment reference")
    folder = Path(".axi")
    for directory in (folder, folder / "runs", folder / "runs" / run_id):
        info = directory.lstat()
        require(stat.S_ISDIR(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 1024,
                "unsafe experiment folder")
    manifest = parse(bounded(directory / "manifest.json", 1 << 20))
    header = b"# Backend40 public diagnostics\n\n"
    raw = bounded(directory / "summary.md", 1 << 20)
    require(raw.startswith(header), "unexpected report")
    saved = parse(raw[len(header):])
    require(saved.pop("evidence", None) == expected == digest(saved), "report mismatch")
    require(manifest["run_id"] == run_id and saved["manifest_hash"] == digest(manifest),
            "manifest mismatch")
    requests, rh = read_file(root / "requests.json")
    oracle, oh = read_file(root / "oracle.json")
    require((rh, oh, digest(requests)) == (manifest["request_hash"], manifest["oracle_hash"],
                                           manifest["split_hash"]), "corpus mismatch")
    validate_suite(requests, oracle)
    mode, arm, repeats = (manifest[k] for k in ("mode", "arm", "repeats"))
    require(type(repeats) is int and 1 <= repeats <= 5, "repeat count")
    if mode == "deterministic":
        require(arm is None and read_file(root / "reference.json")[1] == manifest["reference_hash"],
                "reference mismatch")
        choices = [None]
    else:
        eligible = ARMS[3:] if mode == "replay" else ARMS
        require(mode in ("model", "replay") and arm in (*eligible, "compare"), "experiment mode")
        choices = list(eligible) if arm == "compare" else [arm]
    require(manifest["arms"] == ([] if arm is None else choices), "arm set")
    data = bounded(directory / "results.jsonl", 16 << 20)
    require(data.count(b"\n") <= 1200, "row limit")
    lines = data.split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    require(len(lines) == 40 * repeats * len(choices), "incomplete schedule")
    rows = [parse(line) for line in lines]
    require(digest(rows) == saved["results_hash"], "result mismatch")
    rng = random.Random(manifest["seed"])
    stream = iter(rows)
    for rep in range(repeats):
        order = list(requests)
        rng.shuffle(order)
        for request in order:
            sequence = list(choices)
            rng.shuffle(sequence)
            for selected in sequence:
                row = next(stream)
                key = request["id"]
                require((row["id"], row["split"], row["arm"], row["rep"]) ==
                        (key, request["split"], selected, rep), "schedule mismatch")
                require(row["probes"] == len(oracle[key]) and 0 <= row["passed"] <= row["probes"]
                        and row["status"] in ("PASS", "FAILED", "NOT_RUN"), "invalid counts")
                if row["status"] == "PASS":
                    require(not row["errors"] and row["passed"] == row["probes"], "invalid pass")
                if row["status"] == "NOT_RUN":
                    require(row["usage"] is None, "missing attempt")
                else:
                    require(isinstance(row["usage"], list) and len(row["usage"]) <= 2
                            and all(type(row[k]) is int and row[k] >= 0 for k in ("wall_ns", "cpu_ns")),
                            "invalid costs")
    rebuilt = summarize(manifest, rows, saved["hold"], saved["ended"])
    require(canonical(rebuilt) == canonical(saved), "aggregate mismatch")
    return dict(status="RECONCILED", evidence=expected, summary=rebuilt)

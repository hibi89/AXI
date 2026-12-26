"""Public smoke suite. Identity variants are never sold as independent tasks."""
from .backend import apply, candidate, compile_plan
from .evaluate import grade
from .model import GenerationDeferred, ModelError, Ollama, ModelSession
from .storage import safe_dir, publish
from .task import canonical, digest, require

import json
import platform
import sys
import time
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path


def cases():
    # Each split has its own semantic focus. All share one settlement family.
    groups = {
        "development": [
            [], [0], [1], [-1], [1, 1], [-1, -1], [1, 2], [0, 1], [1, 0],
            [1, 1, 1], [1, 1, 2], [1, 2, 1], [1, 2, 2], [-1, 1], [0, 0],
            [10**12], [-10**12], [10**12, 10**12], [1] * 500, [1] * 499 + [2]],
        "validation": [[1, 2], [1, -1], [0, 0], [5, 5, 5], [5, 2, 5], [1, 2, 3, 4],
                       [10**12] * 5, [-1, -2, -3], [0] * 500, [1, -1] * 250],
        "public_regression": [[1, 2], [1, 1], [1, 1, 2], [1, 2, 1], [0, 1, 0],
                              [0, -1], [-1, -1, -1], [1, 2] * 250, [5] * 499 + [0],
                              [10**12, -10**12]]}
    for split, samples in groups.items():
        for index, amounts in enumerate(samples):
            rows = [{"vendor": ("A", "B")[i % 2] if split == "public_regression" else "A",
                     "receipt": str(i) if split == "validation" else "0",
                     "cents": amount} for i, amount in enumerate(amounts)]
            yield split, index, {"identity": "vendor_receipt" if split == "public_regression"
                                 else "receipt", "conflict": "hold", "rows": rows}


def utc():
    return datetime.now(timezone.utc)


def stamp(now):
    return {"utc": now.isoformat(), "kst": now.astimezone(timezone(timedelta(hours=9))).isoformat()}


def bench(arm, mode, model_name, source):
    require(arm in ("B0", "B1"), "unsupported arm")
    require(mode in ("model", "deterministic"), "mode")
    require(mode != "deterministic" or not model_name, "fixture cannot use model")
    session = ModelSession(model_name)
    run = uuid.uuid4().hex
    root = safe_dir(safe_dir(Path(".axi")) / "runs") / run
    root.mkdir(mode=0o700)
    suite = list(cases())
    manifest = dict(run_id=run, requested_arm=arm, arm=arm if mode == "model" else None,
                    started=stamp(utc()), source=source, suite="settlement-public-v1",
                    split_hash=digest(suite), model=model_name, mode=mode, seed=42,
                    scorer="settlement-exact.v1", python=sys.version.split()[0],
                    platform=platform.system(), order="fixed", repetitions=1,
                    independent_holdout=False, domain_rubric="UNASSESSED")
    manifest.update(weights=session.weights, initial_hold=session.hold)
    publish(root, "manifest.json", canonical(manifest).encode())
    results = []
    with (root / "results.jsonl").open("x", encoding="utf8") as out:
        for split, index, case in suite:
            row = dict(split=split, id=f"{split}-{index}", input_hash=digest(case),
                       status="FAILED", reason=None, correct=None, model_calls=None, usage=None)
            start = time.monotonic_ns()
            model = None
            try:
                if mode == "model" and (not model_name or session.hold):
                    row.update(status="NOT_RUN", reason=session.hold or "no model selected")
                else:
                    if mode == "model":
                        model = session(model_name, limit=2)
                        plan, value = candidate(case, model, retry=arm == "B1")
                    else:
                        plan = compile_plan(case)
                        value = apply(case, plan)
                    assessment = grade(case, value)
                    row.update(assessment, plan=plan, output=value,
                               status="PASS" if assessment["correct"] else "FAILED")
            except GenerationDeferred as err:
                row.update(reason=str(err), status="FAILED" if model and model.history else "NOT_RUN")
            except (ModelError, ValueError) as err:
                row.update(reason=str(err) if isinstance(err, ModelError) else "invalid plan")
            finally:
                if row["status"] != "NOT_RUN":
                    row.update(usage=model.history if model else [],
                               model_calls=len(model.history) if model else 0)
                    row["elapsed_ns"] = time.monotonic_ns() - start
                results.append(row)
                print(canonical(row), file=out, flush=True)
    counts = {s: sum(r["status"] == s for r in results) for s in ("PASS", "FAILED", "NOT_RUN")}
    summary = dict(run_id=run, mode=mode, model_arm=manifest["arm"], counts=counts,
                   denominator=len(results), ended=stamp(utc()), split_hash=manifest["split_hash"],
                   result_hash=digest(results), model_calls=None if counts["NOT_RUN"] else
                   sum(r["model_calls"] for r in results))
    summary.update(hold=session.hold, weights=session.weights,
                   model_identity_verified=bool(session.weights and not session.hold and not counts["NOT_RUN"]),
                   attempted_calls=sum(len(r["usage"] or []) for r in results))
    publish(root, "summary.md", ("# Settlement public regression\n\n"
            "One family only. No independent holdout or domain score.\n\n"
            + json.dumps(summary, indent=2) + "\n").encode())
    return summary

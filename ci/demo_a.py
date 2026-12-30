"""DEMO-A. Only closed, disposable fixtures; no user input or external models."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "ci")]
import project_a as project
import public_mission
from axi import node, registry, storage, model
from axi.__main__ import automatic, main as cli
from axi.preview import plan
from axi.task import digest, parse
from axi.transfer import adapt_json, infer_identity


def capture(fn):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = fn()
    return code, output.getvalue()


def observe_a():
    # Neither D02/D03 nor their expected values enter candidate generation.
    probes = [
        [["x", "u", 17], ["x", "u", 17], ["x", "v", 0]],
        [["x", "u", 17], ["y", "u", 17]],
        [["x", "u", 17], ["y", "u", 21]],
        [["x", "u", 17], ["x", "u", 21]],
    ]
    lessons = []
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for k, v in project.BASE.items():
            project.put(folder/k, v)
        for stage in ("before", "after"):
            if stage == "after":
                project.apply(folder, project.approval(folder))
            observations = []
            for rows in probes:
                status, cents, count = project.trial(folder, rows)
                observations.append(dict(
                    rows=[dict(vendor=v, receipt=r, cents=c) for v,r,c in rows],
                    observed=dict(status=status, total_cents=cents, count=count)))
            assert infer_identity(observations[:1])["status"] == "CHOOSE"
            draft = infer_identity(observations)
            assert draft["status"] == "DRAFT"
            lessons.append(dict(stage=stage, source=project.hashes(project.snapshot(folder)),
                                draft=draft, seed=observations[1]))
        project.restore(folder)
        assert project.snapshot(folder) == project.BASE
    assert [x["draft"]["identity"] for x in lessons] == ["receipt", "vendor_receipt"]
    return lessons


def renamed_input(task):
    path = Path("B/imports/invoices.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    mapping = dict(receipt="ref", vendor="shop", cents="minor")
    raw = [dict(minor=r["cents"], ref=r["receipt"], shop=r["vendor"])
           for r in task["case"]["rows"]]
    path.write_text(json.dumps(raw), encoding="utf8")
    rows = adapt_json(parse(path.read_bytes()), mapping)
    assert rows == task["case"]["rows"]
    return dict(task, case=dict(task["case"], rows=rows))


def snapshot():
    return {str(p): p.read_bytes() for p in Path(".axi").rglob("*") if p.is_file()
            and not p.name.endswith("-shm")}


def exercise(tasks, lessons):
    files = []
    for lesson in lessons:
        seed = lesson["seed"]
        spec = json.loads((ROOT / "fixtures/settlement.json").read_bytes())
        spec["task_id"] = "probe-" + lesson["stage"]
        spec["case"].update(identity=lesson["draft"]["identity"], rows=seed["rows"])
        rid = storage.submit(spec)
        assert automatic(rid)["events"][-1]["state"] == "COMPLETED"
        observed = parse(Path(".axi/workspaces", rid, "out/result.json").read_bytes())
        assert observed == seed["observed"]
        key = registry.extract(rid)["node"]
        assert registry.verify(key, 1)["state"] == "validated"
        registry.change(key, 1, "promote", "synthetic")
        files.append(Path(node.write_package(key, 1)["file"]))
    assert files[0].name == files[1].name
    a, b = tasks["D02-raw"], tasks["D03-raw"]
    assert a["case"]["rows"] == b["case"]["rows"]
    before = snapshot()
    pending = dict(b, case={k:v for k,v in b["case"].items() if k != "identity"})
    question = plan(pending, files)
    assert question["decision"] == "CHOOSE" and not question["allowed_effects"]
    assert question["task_digest"] == digest(pending)
    assert plan(b, files, "settlement.receipt")["reason"] == "settlement_identity_mismatch"
    assert plan(b, files, "missing")["decision"] == "HOLD"
    assert plan(dict(b, approved_capabilities=[]), files)["decision"] == "HOLD"
    assert plan(b, files[::-1], files[0].stem)["selected"]["index"] == 0
    assert plan(b, files, "settlement.vendor_receipt")["selected"]["index"] == 1
    twin = Path("duplicate") / files[1].name
    twin.parent.mkdir()
    for ext in ("", ".axi.json"):
        shutil.copyfile(str(files[1])+ext, str(twin)+ext)
    assert plan(b, [files[1], twin])["decision"] == "CHOOSE"
    twin.write_bytes(b"broken")
    assert plan(b, [twin])["decision"] == "FAILED"
    Path("spec.json").write_text(json.dumps(b), encoding="utf8")
    args = ["experience", "preview", "--spec", "spec.json", *map(str, files)]
    code, raw = capture(lambda: cli(args))
    assert code == 0 and json.loads(raw) == plan(b, files)
    assert snapshot() == before, "preview modified workspace"
    results = {}
    for name in tasks:
        spec = renamed_input(tasks[name])
        choice = plan(spec, files)
        assert choice["decision"] == "READY"
        selected = choice["selected"]
        rid = storage.submit(spec)
        trace = node.operate(SimpleNamespace(op="run", file=files[selected["index"]],
                                            run_id=rid))["events"]
        detail = trace[-2]["detail"]
        assert detail["route"] == "AXNODE" and detail["model_calls"] == 0
        assert detail["activation"] == selected["activation"]
        assert detail["lock"]["node"] == selected["node"]
        value = json.loads(Path(".axi/workspaces", rid, "out/result.json").read_bytes())
        results[name] = dict(value=value, state=trace[-1]["state"], node=selected["node"],
                             version=selected["version"], activation=selected["activation"],
                             digest=selected["body_digest"], route=detail["route"])
    for path, lesson in zip(files, lessons, strict=True):
        key = "settlement." + lesson["draft"]["identity"]
        registry.change(key, 1, "revoke", "synthetic")
        stale = plan(b, [path])
        assert stale["decision"] == "HOLD" and stale["reason"] == "inactive_version"
    return results


def run():
    if not __debug__:
        raise RuntimeError("assertions required")
    tasks, oracle = public_mission.cases()
    _, patch = capture(project.main)
    repair = json.loads(patch.split("PATCH_OK ", 1)[1])
    assert repair["restored"] and repair["conflict_preserved"]
    lessons = observe_a()
    def guard(event, args):
        if event.startswith("socket.") or event in ("subprocess.Popen", "os.system"):
            raise RuntimeError(event)
    sys.addaudithook(guard)
    model.Ollama.generate = lambda *a, **kw: sys.exit(97)
    with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
        results = exercise({t["task_id"]:t for t in tasks}, lessons)
    for name, row in results.items():
        assert row["value"] == oracle[name]
    assert results["D06-raw"]["state"] == "HOLD"
    assert len(results) == 24
    return dict(schema="axi.demo.a.v1", run=os.environ.get("GITHUB_RUN_ID", "manual"),
                A=repair, transfer=lessons, B=results, preview="read_only", model="NOT_RUN",
                limits=["fixed_patch", "manual_column_mapping", "closed_two_policy_inference"])


if __name__ == "__main__":
    print("DEMO_A", json.dumps(run(), sort_keys=True))

"""DEMO-A. Only closed, disposable fixtures; no user input or external models."""
import contextlib
import csv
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
from axi.task import digest


def capture(fn):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = fn()
    return code, output.getvalue()


def renamed_input(task):
    # B has its own column names and order. No oracle fields in the adapter.
    path = Path("B/imports/payments.csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["minor", "ref", "shop"])
        for item in task["case"]["rows"]:
            writer.writerow([item["cents"], item["receipt"], item["vendor"]])
    with path.open(encoding="utf8", newline="") as stream:
        rows = [dict(receipt=r["ref"], vendor=r["shop"], cents=int(r["minor"]))
                for r in csv.DictReader(stream)]
    return dict(task, case=dict(task["case"], rows=rows))


def snapshot():
    return {str(p): p.read_bytes() for p in Path(".axi").rglob("*") if p.is_file()
            and not p.name.endswith("-shm")}


def exercise(tasks):
    files = []
    for name in ("D01-raw", "D03-raw"):
        rid = storage.submit(tasks[name])
        assert automatic(rid)["events"][-1]["state"] == "COMPLETED"
        key = registry.extract(rid)["node"]
        registry.verify(key, 1)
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
    for name in ("D02-raw", "D03-raw", "D06-raw"):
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
    return results


def run():
    if not __debug__:
        raise RuntimeError("assertions required")
    tasks, oracle = public_mission.cases()
    _, patch = capture(project.main)
    repair = json.loads(patch.split("PATCH_OK ", 1)[1])
    assert repair["restored"] and repair["conflict_preserved"]
    def guard(event, args):
        if event.startswith("socket.") or event in ("subprocess.Popen", "os.system"):
            raise RuntimeError(event)
    sys.addaudithook(guard)
    model.Ollama.generate = lambda *a, **kw: sys.exit(97)
    with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
        results = exercise({t["task_id"]:t for t in tasks})
    for name, row in results.items():
        assert row["value"] == oracle[name]
    assert results["D06-raw"]["state"] == "HOLD"
    return dict(schema="axi.demo.a.v1", run=os.environ.get("GITHUB_RUN_ID", "manual"),
                A=repair, B=results, preview="read_only", model="NOT_RUN",
                limits=["fixed_patch", "manual_column_mapping", "separate_registry_training"])


if __name__ == "__main__":
    print("DEMO_A", json.dumps(run(), sort_keys=True))

"""DEMO-A. Only closed, disposable fixtures; no user input or external models."""
import contextlib
import io
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile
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
from axi import repair
from axi.lesson_bridge import adapt_json, infer_identity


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
    # Opening a WAL database in read-only mode can create an empty WAL
    # and a shared-memory index. Compare logical records AND persistent bytes.
    import sqlite3
    ledger = Path(".axi/store.sqlite")
    with contextlib.closing(sqlite3.connect(ledger.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        records = tuple(db.iterdump())
    files = {str(p): p.read_bytes() for p in Path(".axi").rglob("*") if p.is_file()
             and p != ledger.with_name("store.sqlite-shm")}
    return records, files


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
    wal = Path(".axi/store.sqlite-wal")
    initial = wal.stat().st_size if wal.exists() else None
    before = snapshot()
    opened = wal.stat().st_size if wal.exists() else None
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
    after = snapshot()
    assert before[0] == after[0], "preview changed ledger records"
    assert before[1] == after[1], [k for k in set(before[1]) | set(after[1])
                                   if before[1].get(k) != after[1].get(k)]
    results = {}
    for name in tasks:
        spec = renamed_input(tasks[name])
        choice = plan(spec, files)
        assert choice["decision"] == "READY"
        selected = choice["selected"]
        rid = storage.submit(spec)
        trace = node.operate(SimpleNamespace(op="run", file=files[selected["index"]],
                                            expect_preview=selected["binding"], run_id=rid))["events"]
        detail = trace[-2]["detail"]
        assert detail["route"] == "AXNODE" and detail["model_calls"] == 0
        assert detail["activation"] == selected["activation"]
        assert detail["lock"]["node"] == selected["node"]
        value = json.loads(Path(".axi/workspaces", rid, "out/result.json").read_bytes())
        results[name] = dict(value=value, state=trace[-1]["state"], node=selected["node"],
                             version=selected["version"], activation=selected["activation"],
                             digest=selected["body_digest"], route=detail["route"])
    # A rollback may restore identical bytes, but never the previous approval epoch.
    prior = plan(b, files, "정산")["selected"]
    key = prior["node"]
    rid = storage.submit(b)
    assert automatic(rid)["events"][-1]["state"] == "COMPLETED"
    replacement = registry.extract(rid)
    assert replacement["node"] == key and replacement["version"] == 2
    assert registry.verify(key, 2)["state"] == "validated"
    registry.change(key, 2, "promote", "synthetic")
    registry.change(key, 1, "rollback", "synthetic")
    refreshed = plan(b, files)["selected"]
    assert prior["activation"] != refreshed["activation"]
    assert prior["body_digest"] == refreshed["body_digest"]
    for target, binding in [(b, prior["binding"]),
                            (dict(b, task_id="different"), refreshed["binding"])]:
        rid = storage.submit(target)
        try:
            node.operate(SimpleNamespace(op="run", file=files[prior["index"]],
                                         expect_preview=binding, run_id=rid))
        except storage.PackageHold as exc:
            assert str(exc) == "preview_changed"
        else:
            raise AssertionError("stale approval accepted")
        assert storage.report(rid)["events"][-1]["state"] == "HOLD"
        assert not Path(".axi/workspaces", rid).exists()
    for path, lesson in zip(files, lessons, strict=True):
        key = "settlement." + lesson["draft"]["identity"]
        registry.change(key, 1, "revoke", "synthetic")
        stale = plan(b, [path])
        assert stale["decision"] == "HOLD" and stale["reason"] == "inactive_version"
    return results, [initial, opened]


def program_checks(tasks):
    """Only execute independently pinned fixture texts, never arbitrary patches."""
    request = "거래처마다 전표 번호를 따로 세 줘"
    a = repair.draft("A", request)
    b = repair.draft("B", request)
    assert {c["file"]:c["after"] for c in a["changes"]} == project.hashes(project.TARGET)
    assert {c["file"]:c["before"] for c in a["changes"]} == project.hashes(project.BASE)
    assert len(b["changes"]) == 1
    # Reference implementation is intentionally fixed and separate from the AST rewriter.
    src = repair.JSON_PROGRAM
    fixed = src.replace('reference = item["ref"]',
                        'reference = (item["shop"], item["ref"])')
    assert repair.checksum(fixed) == b["changes"][0]["after"]
    assert src != fixed
    with tempfile.TemporaryDirectory() as folder, contextlib.chdir(folder):
        results = {}
        for name in ("D03-raw", "D05-raw", "D06-raw", "D08-raw"):
            renamed_input(tasks[name])
            results[name] = []
            for stage, program in (("original", src), ("candidate", fixed)):
                file = Path("B", stage, "lib/reconcile.py").absolute()
                file.parent.mkdir(parents=True, exist_ok=True)
                project.put(file, program)
                assert project.read(file) == program
                value = subprocess.check_output([sys.executable, "-I", "-B", str(file)],
                                                cwd="B", timeout=8)
                results[name].append(json.loads(value))
        assert results["D03-raw"] == [["OK", 150, 2], ["OK", 250, 3]]
        sys.path.insert(0, str(ROOT / "packaging"))
        import build
        bundle = build.build()
        with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
            Path("axi.pyz").write_bytes(archive.read("axi.pyz"))
        code = [sys.executable, "-I", "-B", "axi.pyz", "repair-preview"]
        for key, phrase, expected in (("A", request, 0), ("B", request, 0),
                                      ("B", "중복을 빼 줘", 3), ("A", "보내 줘", 3)):
            proc = subprocess.run(code + [key, phrase], capture_output=True, timeout=12)
            assert proc.returncode == expected, proc.stderr
            assert json.loads(proc.stdout) == repair.draft(key, phrase)
        assert not Path(".axi").exists()
    return dict(A=a["review_digest"], B=b["review_digest"], cases=results,
                package=hashlib.sha256(bundle).hexdigest())


def run():
    if not __debug__:
        raise RuntimeError("assertions required")
    tasks, oracle = public_mission.cases()
    programs = program_checks({t["task_id"]:t for t in tasks})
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
        results, wal_sizes = exercise({t["task_id"]:t for t in tasks}, lessons)
    for name, row in results.items():
        assert row["value"] == oracle[name]
    for name, (old, new) in programs["cases"].items():
        expected = oracle[name]
        assert new == [expected["status"], expected["total_cents"], expected["count"]]
    assert results["D06-raw"]["state"] == "HOLD"
    assert len(results) == 24
    return dict(schema="axi.demo.a.v1", run=os.environ.get("GITHUB_RUN_ID", "manual"),
                A=repair, programs=programs, transfer=lessons, B=results, wal_before_read=wal_sizes, preview="read_only", model="NOT_RUN",
                limits=["pinned_fixture_execution", "manual_column_mapping", "closed_two_policy_inference"])


if __name__ == "__main__":
    print("DEMO_A", json.dumps(run(), sort_keys=True))

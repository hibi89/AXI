"""Public development cases only. The solver child receives just the task specs."""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PIN = "8c49dce09eac00e8ca8883f1894513a7f79ea14dc1238b50cada80f13b664b25"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def inventory():
    for folder in ("tests", "ci"):
        for path in sorted((ROOT / folder).rglob("*.py")):
            raw = path.read_text(encoding="utf8")
            pins = sorted(set(re.findall(r"AXI-([a-f0-9]{7})\.zip", raw)))
            hashes = sorted(set(re.findall(r"\b[a-f0-9]{64}\b", raw)))
            build = bool(re.search(r"build\.py|import build|build\(\)", raw))
            other = bool(re.search(r"\.zip|\.pyz|unpack\(|ZipFile", raw))
            print("INVENTORY", json.dumps([path.relative_to(ROOT).as_posix(), pins, hashes, build, other]))


def cases():
    suite = json.loads((ROOT / "docs/settlement_cases.v1.json").read_bytes())
    template = (ROOT / "fixtures/settlement.json").read_bytes()
    base = json.loads(template)
    tasks, oracle = [], {}
    assert suite["columns"] == ["vendor", "receipt", "cents"]
    for item in suite["cases"]:
        source = suite["inputs"][item["input"]]
        assert 0 < len(source) < 500
        for suffix, rows in (("raw", source), ("reverse", source[::-1]), ("repeat", source + source[:1])):
            task = copy.deepcopy(base)
            uid = item["id"] + "-" + suffix
            assert uid not in oracle
            task["task_id"] = uid
            values = {}
            for vendor, receipt, cents in rows:
                assert type(vendor) is str and type(receipt) is str and type(cents) is int
                key = (vendor, receipt) if item["identity"] == "vendor_receipt" else receipt
                values.setdefault(key, set()).add(cents)
            task["case"].update(identity=item["identity"], rows=[
                dict(zip(suite["columns"], row, strict=True)) for row in rows])
            conflict = any(len(v) > 1 for v in values.values())
            answer = dict(status="HOLD" if conflict else "OK",
                          count=None if conflict else len(values),
                          total_cents=None if conflict else sum(sum(v) for v in values.values()))
            assert answer == item["expected"] and not {"pairs", "expected"}.intersection(task)
            oracle[uid] = answer
            tasks.append(task)
    assert len(tasks) == 24 and sum(x["status"] == "HOLD" for x in oracle.values()) == 6
    assert json.loads(template) == base
    return tasks, oracle


def worker(target, mode):
    def guard(event, args):
        if event.startswith("socket.") or event in ("subprocess.Popen", "os.system"):
            os._exit(98)
    sys.addaudithook(guard)
    sys.path.insert(0, target)
    from axi import storage, node, registry, model
    from axi.__main__ import automatic
    from axi.task import digest
    assert str(node.__file__).startswith(target)
    model.Ollama.generate = lambda *args, **kwargs: os._exit(97)
    tasks = json.load(sys.stdin)
    files = {}
    if mode == "AXNODE":
        for spec in tasks:
            if spec["task_id"] not in ("D01-raw", "D03-raw"):
                continue
            start = time.perf_counter_ns()
            rid = storage.submit(spec)
            assert automatic(rid)["events"][-1]["state"] == "COMPLETED"
            key = registry.extract(rid)["node"]
            registry.verify(key, 1)
            registry.change(key, 1, "promote", "synthetic")
            path = Path(node.write_package(key, 1)["file"])
            files[spec["case"]["identity"]] = path
            print("PREP", json.dumps([key, sha(path.read_bytes()), time.perf_counter_ns()-start]))
        assert len(files) == 2
    for t in tasks:
        rid = storage.submit(t)
        identity = t["case"]["identity"]
        trace = (automatic(rid) if mode == "L1" else node.operate(
            SimpleNamespace(op="run", file=files[identity], run_id=rid)))["events"]
        detail = trace[-2]["detail"]
        assert detail["route"] == mode and detail["model_calls"] == 0
        if mode == "AXNODE":
            assert detail["lock"]["version"] == 1 and detail["activation"] > 0
        raw = Path(".axi/workspaces", rid, "out/result.json").read_bytes()
        assert sha(raw) == trace[-1]["detail"]["artifact"]
        assert trace[0]["detail"]["task_digest"] == digest(t)
        print("PAIR", json.dumps(dict(case=t["task_id"], route=mode, task=digest(t),
              input=digest(t["case"]), output=sha(raw), value=json.loads(raw),
              state=trace[-1]["state"], activation=detail.get("activation"),
              version=detail.get("lock", {}).get("version"))), flush=True)
    for identity, path in files.items():
        opposite = next(t for t in tasks if t["case"]["identity"] != identity)
        rid = storage.submit(opposite)
        try:
            node.operate(SimpleNamespace(op="run", file=path, run_id=rid))
        except (PermissionError, ValueError):
            pass
        last = storage.report(rid)["events"][-1]
        assert last["state"] in ("FAILED", "HOLD") and "artifact" not in last["detail"]
        assert not Path(".axi/workspaces", rid, "out/result.json").exists()
        print("REFUSAL", json.dumps([identity, last["state"], last["detail"]["reason"]]))


def main():
    archive = ROOT / "packaging/AXI-c2ad53a.zip"
    assert sha(archive.read_bytes()) == PIN
    tasks, oracle = cases()
    records = {}
    with TemporaryDirectory() as temp:
        root = Path(temp)
        with zipfile.ZipFile(archive) as z:
            target = z.extract("axi.pyz", root)
            assert json.loads(z.read("fixtures/settlement.json")) == json.loads((ROOT/"fixtures/settlement.json").read_bytes())
        for mode in ("L1", "AXNODE"):
            dest = root / mode
            dest.mkdir()
            p = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), target, mode],
                               input=json.dumps(tasks), text=True, stdout=subprocess.PIPE,
                               cwd=dest, timeout=90)
            if p.returncode:
                print(p.stdout[-600:])
                raise RuntimeError(p.returncode)
            for line in p.stdout.splitlines():
                print(line)
                if line.startswith("PAIR "):
                    row = json.loads(line[5:])
                    uid = row["case"]
                    assert row["value"] == oracle[uid]
                    assert row["state"] == ("COMPLETED" if oracle[uid]["status"] == "OK" else "HOLD")
                    key = uid, mode
                    assert key not in records
                    records[key] = row
    for uid in oracle:
        a, b = records[uid,"L1"], records[uid,"AXNODE"]
        assert (a["task"], a["output"]) == (b["task"], b["output"])
    assert records["D01-raw","L1"]["input"] != records["D07-raw","L1"]["input"]
    assert len(records) == 48
    print("MISSION_OK", PIN, len(records))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if len(sys.argv) == 3:
        worker(*sys.argv[1:])
    else:
        inventory()
        main()

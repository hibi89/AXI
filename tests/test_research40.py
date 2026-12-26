"""Public synthetic evidence-handling regression. No remote retrieval or model."""
from collections import Counter
from contextlib import chdir
import hashlib
import json
from pathlib import Path
import tempfile
import time
import unittest

from axi.__main__ import automatic
from axi.storage import report, submit

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/research40/v1"


def read(name):
    return (DATA / name).read_bytes().replace(b"\r\n", b"\n")


def attempt(item):
    task = json.loads((ROOT / "fixtures/research.evidence.json").read_bytes())
    task.update(case=item["case"], task_id=item["id"])
    with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
        run = submit(task)
        error = None
        try:
            automatic(run)
        except ValueError as exc:
            error = type(exc).__name__
        trace = report(run)["events"]
        last = trace[-1]
        path = Path(".axi/workspaces") / run / task["output_schema"]["path"]
        objects = Path(".axi/objects")
        if error:
            if (error == "ValueError" and last["state"] == "FAILED"
                    and last["detail"]["reason"] == error and not last["detail"]["usage"]
                    and "artifact" not in last["detail"] and not path.exists()
                    and not objects.exists()):
                return "REJECT", None
            return "ERROR", None
        prior = trace[-2]
        if (prior["state"] != "EVALUATING" or prior["detail"]["route"] != "L1"
                or prior["detail"]["model_calls"] != 0):
            return "ROUTE_ERROR", None
        key = last["detail"]["artifact"]
        raw = (objects / key).read_bytes()
        if hashlib.sha256(raw).hexdigest() != key or raw != path.read_bytes():
            return "OBJECT_ERROR", None
        return last["state"], json.loads(raw)


def score(item, answer, state, result):
    status = answer["status"]
    if status == "REJECT":
        return state == "REJECT" and result is None
    sources = item["case"]["sources"]
    groups = {}
    for index, src in enumerate(sources):
        if index not in answer["expired"]:
            groups.setdefault(src["subject"], {}).setdefault(src["value"], []).append(src)
    target = dict(status=status, online_verified=False, claims=groups, disputed=answer["disputed"],
                  expired=[sources[i]["url"] for i in answer["expired"]])
    return state == ("COMPLETED" if status == "OK" else "HOLD") and result == target


class Research40(unittest.TestCase):
    def test_evidence_v1(self):
        lines = read("cases.jsonl")
        cases = [json.loads(line) for line in lines.splitlines()]
        self.assertEqual([row["id"] for row in cases], [f"R{i:02d}" for i in range(1, 41)])
        self.assertEqual(len({row["family"] for row in cases}), 40)
        self.assertEqual(Counter(row["split"] for row in cases),
                         dict(development=20, validation=10, reserved=10))
        samples = []
        for row in cases:
            start = time.perf_counter_ns()
            try:
                state, result = attempt(json.loads(json.dumps(row)))
            except Exception as exc:
                state, result = type(exc).__name__, None
            samples.append((state, result, time.perf_counter_ns() - start))
        labels = read("oracle.json")
        oracle = json.loads(labels)
        self.assertEqual(set(oracle), {row["id"] for row in cases})
        self.assertEqual(Counter(a["status"] for a in oracle.values()), dict(OK=9, HOLD=10, REJECT=21))
        print("EVIDENCE_HASH", hashlib.sha256(lines).hexdigest(), hashlib.sha256(labels).hexdigest(), flush=True)
        failed = []
        for row, (state, result, elapsed) in zip(cases, samples, strict=True):
            key = row["id"]
            passed = score(row, oracle[key], state, result)
            print("EVIDENCE_CASE", json.dumps(dict(id=key, split=row["split"], ns=elapsed,
                  expected=oracle[key]["status"], state=state, passed=passed)), flush=True)
            if not passed:
                failed.append(key)
        self.assertEqual(failed, [])

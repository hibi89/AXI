"""Preserve attempted model failures while distinguishing pre-generation holds."""
from contextlib import chdir
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_generation_slot import ROOT, unpack


DRIVER = """
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from axi import backend40, bench, model
corpus = Path(sys.argv[2])
model.local_model = lambda *a, **kw: dict(name="fixture:latest", digest="b"*64, size=123, quantization="Q4")
def deny(*args, **kwargs):
    raise AssertionError("unexpected generate request")
model.http.client.HTTPConnection = deny
def rows(summary):
    path = Path(".axi/runs") / summary["run_id"] / "results.jsonl"
    return [json.loads(line) for line in path.read_bytes().splitlines()]
out = {}
for arm in ("B0", "B1"):
    result = bench.bench(arm, "model", "fixture", "synthetic")
    entries = rows(result)
    assert all(r["reason"] == "model_busy" for r in entries)
    out[arm] = [result["denominator"], result["counts"], result["attempted_calls"]]
summary = backend40.run(corpus, "model", "fixture", "compare", "synthetic", repeats=1)
entries = rows(summary)
assert all(r["errors"] == ["model_busy"] for r in entries)
assert all(r["usage"] is None if r["status"] == "NOT_RUN" else r["usage"] == [] for r in entries)
verified = backend40.inspect_benchmark(corpus, summary["run_id"], summary["evidence"])
assert verified["status"] == "RECONCILED"
out["matrix"] = [summary["denominator"], summary["counts"], summary["model_calls"]]
out["pairs"] = {k: v["observed"] for k,v in summary["paired_vs_B0"].items()}
print(json.dumps(out))
"""


def exercise(case, bundle=None):
    from axi.model import _generation_slot
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        old = unpack(case, base/"old", "AXI-7177d3b.zip",
                     "0dbbcfca64772502f09324b77d8837936b612b334d142fe5434bf0d45275feb0")
        new = unpack(case, base/"new", *bundle) if bundle else ROOT/"src"
        results = {}
        with _generation_slot():
            for label, target in (("previous", old), ("current", new)):
                workspace = base/label
                workspace.mkdir()
                proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", DRIVER,
                                       str(target), str(ROOT/"benchmarks"/"backend40")],
                                      cwd=workspace, capture_output=True, timeout=65)
                case.assertEqual(proc.returncode, 0, proc.stderr[-650:])
                data = json.loads(proc.stdout)
                current = label == "current"
                for group in ("B0", "B1", "matrix"):
                    n, counts, calls = data[group]
                    case.assertGreater(n, 0)
                    case.assertEqual(counts, dict(PASS=0, FAILED=0 if current else n,
                                                  NOT_RUN=n if current else 0))
                    case.assertEqual(calls, None if current and group == "matrix" else 0)
                case.assertEqual(data["matrix"][0], 240)
                case.assertEqual(data["pairs"], {"B"+str(i): 0 if current else 40 for i in range(1,6)})
                results[label] = data
        print("SLOT_ACCOUNT", json.dumps(dict(bundle=bool(bundle), results=results)), flush=True)


class Accounting(unittest.TestCase):
    def test_account_source(self):
        exercise(self)

    def test_before_and_after_attempt(self):
        from axi import model, bench, backend40
        with tempfile.TemporaryDirectory() as tmp, chdir(tmp), \
                patch.object(model, "local_model", return_value={"name":"synthetic"}):
            corpus = ROOT/"benchmarks"/"backend40"
            for started in (False, True):
                invoked = []
                def attempt(engine, prompt):
                    invoked.append(1)
                    if started and not engine.history:
                        engine.history.append(dict(status="ok", prompt_tokens=7, eval_tokens=1))
                        return {"invalid": True}
                    raise model.GenerationDeferred("model_slot_unavailable")
                with patch.object(model.Ollama, "generate", attempt):
                    a = bench.bench("B1", "model", "synthetic", "synthetic")
                    b = backend40.run(corpus, "model", "synthetic", "B1", "synthetic", repeats=1)
                total = a["denominator"] + b["denominator"]
                self.assertEqual(len(invoked), total * (2 if started else 1))
                for report in (a, b):
                    expected = "FAILED" if started else "NOT_RUN"
                    self.assertEqual(report["counts"][expected], report["denominator"])
                    path = Path(".axi/runs")/report["run_id"]/"results.jsonl"
                    for line in path.read_bytes().splitlines():
                        row = json.loads(line)
                        if started:
                            self.assertEqual(len(row["usage"]), 1)
                            self.assertEqual(row["usage"][0]["prompt_tokens"], 7)
                        else:
                            self.assertIsNone(row["usage"])
                self.assertEqual(b["groups"]["B1"]["calls"], 40 if started else None)
                self.assertEqual(a["attempted_calls"], a["denominator"] if started else 0)

    def test_account_archive(self):
        exercise(self, ("AXI-2a1d8fc.zip", "61663bd9ffafb26c72197f38fdf4e98fe6d4376ccd6f0ca85fd9f29b1855762e"))

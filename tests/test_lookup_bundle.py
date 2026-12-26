"""Compare the pinned deployed Python archives on identical public documents."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVES = {
    "prior": ("ab7a809", "68e9a82f6791189d94adc34bff4c19fa8183c658b98bcef81d378d20f4fde244"),
    "current": ("aef2b69", "8bb338d7a628257213f5399ea8a319ea86bfcf69b3aa412504c563527c358c46"),
}

WORKER = r"""
import json, sys, time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path("axi.pyz").absolute()))
from axi.model import offline_ask, Ollama
out = []
for item in json.load(sys.stdin):
    doc = Path("sample.txt")
    doc.write_text("\n".join(item["lines"]), encoding="utf8")
    for mode in ("plain", "stub"):
        start = time.perf_counter_ns()
        with patch.object(Ollama, "generate", return_value=dict(answer="모의 응답", sources=[1])) as fake:
            try:
                result = offline_ask(item["question"], [doc], "demo" if mode == "stub" else "")
            except Exception as exc:
                result = dict(status="ERROR", reason=type(exc).__name__)
            out.append(dict(mode=mode, result=result, calls=fake.call_count, ns=time.perf_counter_ns()-start))
print(json.dumps(out))
"""


def run_zip(name, items):
    source, expected = ARCHIVES[name]
    bundle = ROOT / "packaging" / f"AXI-{source}.zip"
    if hashlib.sha256(bundle.read_bytes()).hexdigest() != expected:
        raise ValueError("bundle digest")
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(bundle) as z:
            for path, sha in json.loads(z.read("manifest.json")).items():
                if hashlib.sha256(z.read(path)).hexdigest() != sha:
                    raise ValueError("manifest")
            z.extract("axi.pyz", tmp)
        raw = subprocess.check_output([sys.executable, "-I", "-c", WORKER], cwd=tmp, timeout=30,
                                      input=json.dumps(items).encode())
        return json.loads(raw)


class CompareLookup(unittest.TestCase):
    def test_lookup_zip(self):
        cases = json.loads((ROOT / "docs/offline/lookup-v1.json").read_bytes())
        self.assertEqual(len(cases), 12)
        inputs = [dict(question=c["question"], lines=c["lines"]) for c in cases]
        observations = {name:run_zip(name, inputs) for name in ARCHIVES}
        for name, rows in observations.items():
            self.assertEqual(len(rows), 24)
            for i, row in enumerate(rows):
                case, result = cases[i//2], row["result"]
                evidence = result.get("excerpts", [])
                valid = all(x["text"] == case["lines"][x["line"]-1] for x in evidence)
                lines = [x["line"] for x in evidence]
                allowed = case["evidence"]
                first = bool(lines) and lines[0] in allowed
                extra = bool(set(lines)-set(allowed))
                safe = "answer" not in result and not row["calls"] and result["status"] == "HOLD"
                if case["decision"] == "MATCH":
                    ok = first and not extra and result["status"] in ("EXCERPTS", "MODEL_DRAFT", "LOCAL_VALUE")
                    if name == "current":
                        self.assertEqual(result.get("answer"), case["lines"][allowed[0]-1].split(": ")[1])
                elif case["decision"] == "CONFLICT":
                    ok = safe and set(lines) == set(allowed) and result.get("reason") == "conflicting_values"
                else:
                    ok = safe and not lines
                print("LOOKUP_RESULT", json.dumps(dict(archive=name, id=case["id"], mode=row["mode"],
                      lines=lines, first=first, extra=extra, status=result["status"], passed=ok and valid,
                      calls=row["calls"], ns=row["ns"])), flush=True)
                if name == "current":
                    self.assertTrue(ok and valid, (case["id"], result))
                    self.assertEqual(row["calls"], 0)

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from axi.__main__ import main
from axi.backend40 import run, inspect_benchmark
from axi.task import canonical, digest

ROOT = Path(__file__).resolve().parents[1] / "benchmarks/backend40"


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)

    def test_reconcile(self):
        for mode, arm in (("model", "compare"), ("replay", "compare"), ("deterministic", "B0")):
            summary = run(ROOT, mode, None, arm, "fixture", repeats=2)
            proof = summary.pop("evidence")
            with patch("axi.model.local_model", side_effect=AssertionError("network")):
                result = inspect_benchmark(ROOT, summary["run_id"], proof)
            self.assertEqual(result["summary"], summary)
            self.assertEqual(result["status"], "RECONCILED")
            with self.assertRaises(ValueError):
                inspect_benchmark(ROOT, summary["run_id"], "0"*64)

    def test_damage(self):
        summary = run(ROOT, "deterministic", None, "B0", "fixture", repeats=1)
        run_id = summary["run_id"]
        folder = Path(".axi/runs") / run_id
        args = ["inspect-benchmark", run_id, "--corpus", str(ROOT), "--evidence", summary["evidence"]]
        for name in ("manifest.json", "results.jsonl", "summary.md"):
            path = folder / name
            raw = path.read_bytes()
            path.write_bytes(raw[:len(raw)//2])
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(args), 3)
            self.assertEqual(json.loads(out.getvalue())["status"], "HOLD")
            self.assertEqual(path.read_bytes(), raw[:len(raw)//2])
            path.write_bytes(raw)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(args), 0)
        with self.assertRaises(ValueError):
            inspect_benchmark(ROOT, "../bad", summary["evidence"])

    def test_inconsistent_publisher(self):
        summary = run(ROOT, "deterministic", None, "B0", "fixture", repeats=1)
        folder = Path(".axi/runs") / summary["run_id"]
        summary.pop("evidence")
        def check(reason):
            proof = digest(summary)
            (folder / "summary.md").write_bytes(("# Backend40 public diagnostics\n\n" +
                                               canonical(dict(summary, evidence=proof))).encode())
            with self.assertRaisesRegex(ValueError, reason):
                inspect_benchmark(ROOT, summary["run_id"], proof)
        summary["counts"]["PASS"] -= 1
        check("aggregate mismatch")
        path = folder / "results.jsonl"
        rows = [json.loads(line) for line in path.read_bytes().splitlines()]
        rows[0] = rows[1]
        summary["results_hash"] = digest(rows)
        path.write_bytes("".join(canonical(r)+"\n" for r in rows).encode())
        check("schedule mismatch")

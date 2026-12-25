import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from axi.backend40 import run, score, solve
from axi.expression import Program
from axi.model import Ollama
from axi.task import parse

ROOT = Path(__file__).resolve().parents[1] / "benchmarks/backend40"


class Backend40(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)

    def test_all(self):
        summary = run(ROOT, "deterministic", None, "B0", "test")
        path = Path(".axi/runs") / summary["run_id"]
        rows = [parse(s) for s in (path / "results.jsonl").read_text().splitlines()]
        self.assertEqual([(r["id"], r["errors"]) for r in rows if r["status"] != "PASS"], [])
        self.assertEqual(summary["counts"]["PASS"], 120)
        self.assertEqual(summary["passed_probes"], 285)
        self.assertEqual(summary["model_calls"], 0)
        self.assertIsNone(summary["arm"])
        self.assertGreater(summary["max_python_peak_bytes"], 0)

    def test_no_model(self):
        summary = run(ROOT, "model", None, "B0", "test", repeats=1)
        self.assertEqual(summary["counts"]["NOT_RUN"], 40)
        self.assertIsNone(summary["model_calls"])
        self.assertIsNone(summary["median_ns"])

    def test_blind_retry(self):
        log = []
        def mock(payload, timeout):
            log.append(payload["prompt"])
            return dict(done=True, response='{"expression":"a+1"}' if len(log)>1 else '{}')
        provider = Ollama("fixture", limit=2, transport=mock)
        request = dict(id="private-label", inputs=["a"], request="Increment the integer", split="test")
        program, _ = solve(request, provider, 1)
        self.assertEqual(score(program, [({"a": 23781}, 23782)])[0], 1)
        self.assertEqual(len(log), 2)
        self.assertFalse(any(v in str(log) for v in ("private-label", "23781", "23782")))
        self.assertEqual(score(Program("1"), [({}, True)])[0], 0)
        self.assertEqual(score(Program("1//a"), [({"a": 0}, 1), ({"a": 1}, 1)])[0], 1)

    def test_limits(self):
        for expr in ("x.attr", "open('file')", "lambda: 1", "2**4",
                     "range(5000)", "['a']*50000", "[x for x in range(512) for y in range(512)]",
                     "None if True else x.method()"):
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                Program(expr).run({})

    def test_failure_denominator(self):
        def provider(name, limit):
            def timeout(*args):
                raise TimeoutError
            return Ollama(name, limit=limit, transport=timeout)
        with patch("axi.backend40.read_file", wraps=__import__("axi.backend40", fromlist=["read_file"]).read_file) as read:
            summary = run(ROOT, "model", "fake", "B1", "test", repeats=1, provider=provider)
            self.assertEqual(summary["counts"]["FAILED"], 40)
            self.assertEqual(summary["model_calls"], 80)
            self.assertEqual([args.args[0].name for args in read.call_args_list], ["requests.json", "oracle.json"])

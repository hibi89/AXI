import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class AccountingBundle(unittest.TestCase):
    def test_accounting_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-66679b2.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "e9d774aae79e01c1f891e41517dda60d4292af46ecc21656f205f21f9c8ee853")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable, "-I", "axi.pyz", *args], cwd=tmp, timeout=30))
            def submit(spec):
                return cli("task", "submit", "--spec", spec)["run_id"]
            def auto(route):
                run = submit("fixtures/cart.json")
                events = cli("run", run, "--auto")["events"]
                info = events[-2]["detail"]
                self.assertEqual(info["route"], route)
                self.assertEqual(info["model_calls"], 0)
                self.assertEqual(events[-1]["state"], "COMPLETED")
                obj = Path(tmp) / ".axi/objects" / events[-1]["detail"]["artifact"]
                self.assertEqual(json.loads(obj.read_bytes()), {"value": 130})
                return run

            src = submit("fixtures/cart.json")
            cli("run", src, "--program", "fixtures/cart-expression.json")
            draft = cli("experience", "extract", src)
            node, version = draft["node"], str(draft["version"])
            cli("experience", "verify", node, version, "--checks", "fixtures/cart-validation.json")
            cli("experience", "promote", node, version, "--reason", "synthetic-cart")
            first = auto("L2")
            (Path(tmp) / "expected.json").write_text('{"value":130}', encoding="utf8")
            cli("experience", "confirm-result", first, "--expected", "expected.json",
                "--through", "2099-12-31")
            auto("L0")
            cli("experience", "withdraw-result", first)
            auto("L2")
            costs = cli("experience", "details", node, version)["costs"]
            self.assertEqual(costs["uses"], 3)
            self.assertEqual(costs["results_reused"], 1)
            self.assertGreater(costs["lifecycle"]["accounted_ns"], 0)
            summary = cli("bench", "run", "--suite", "backend40", "--mode", "deterministic", "--arm", "B0")
            proof = summary.pop("evidence")
            run_id = summary["run_id"]
            checked = cli("inspect-benchmark", run_id, "--evidence", proof)
            self.assertEqual(checked["status"], "RECONCILED")
            self.assertEqual(checked["summary"], summary)
            self.assertEqual(summary["counts"]["PASS"], 120)
            path = Path(tmp) / ".axi/runs" / run_id / "results.jsonl"
            path.write_bytes(path.read_bytes().splitlines()[0])
            held = subprocess.run([sys.executable, "-I", "axi.pyz", "inspect-benchmark", run_id,
                                   "--evidence", proof], cwd=tmp, capture_output=True, timeout=30)
            self.assertEqual(held.returncode, 3)
            self.assertEqual(json.loads(held.stdout)["status"], "HOLD")

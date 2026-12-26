import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class AutoBundle(unittest.TestCase):
    def test_automatic_paths(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-20e2fd5.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "bbc0a8ee425722099b846e0a522bd8196061b5d2a18272d7e7ef8906c2d5bc6f")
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
            def invoke(code, *args):
                proc = subprocess.run([sys.executable, "-I", "axi.pyz", *args],
                                      cwd=tmp, timeout=25, capture_output=True)
                self.assertEqual(proc.returncode, code, proc.stderr[-300:])
                return json.loads(proc.stdout or proc.stderr)

            spec = "fixtures/settlement.json"
            events = cli("run", submit(spec), "--auto", "demo:cloud")["events"]
            self.assertEqual(events[-2]["detail"]["selection_reason"], "settlement_rule")
            self.assertEqual(events[-2]["detail"]["model_calls"], 0)
            forced = submit(spec)
            invoke(2, "run", forced, "--model", "demo:cloud")
            failure = cli("report", "--run", forced)["events"][-1]
            self.assertEqual(failure["detail"]["reason"], "local_id_required")
            cart = "fixtures/cart.json"
            held = invoke(3, "run", submit(cart), "--auto")["events"][-1]
            self.assertEqual(held["detail"]["reason"], "no_approved_expression_or_model")
            run = submit(cart)
            cli("run", run, "--program", "fixtures/cart-expression.json")
            name = cli("experience", "extract", run)["node"]
            cli("experience", "verify", name, "1", "--checks", "fixtures/cart-validation.json")
            cli("experience", "promote", name, "1", "--reason", "bundle")
            reused = cli("run", submit(cart), "--auto", "demo:cloud")["events"][-2]["detail"]
            self.assertEqual(reused["selection_reason"], "approved_expression")
            self.assertEqual(reused["model_calls"], 0)

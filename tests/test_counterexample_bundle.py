import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class CounterexampleBundle(unittest.TestCase):
    def test_counterexample_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-02386f4.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "98fc2fd6164026560b6cf1e4881401d934e50594d8729bbd71fc7d20cfbb3fc2")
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
            root = Path(tmp)
            expr = json.loads((root/"fixtures/cart-expression.json").read_bytes())
            expr["expression"] += " if len(prices)<3 else 0"
            (root/"old.json").write_text(json.dumps(expr), encoding="utf8")
            task = json.loads((root/"fixtures/cart.json").read_bytes())
            task["case"] = dict(prices=[10, 15, 22], discount=6)
            (root/"third.json").write_text(json.dumps(task), encoding="utf8")
            (root/"answer.json").write_text(json.dumps({"value":41}), encoding="utf8")
            def draft(plan):
                src = submit("fixtures/cart.json")
                cli("run", src, "--program", plan)
                result = cli("experience", "extract", src)
                return result["node"], str(result["version"])
            def blocked(code, *args):
                child = subprocess.run([sys.executable, "-I", "axi.pyz", *args], cwd=tmp,
                                       capture_output=True, timeout=30)
                self.assertEqual(child.returncode, code, child.stderr)
                return json.loads(child.stdout) if child.stdout else None
            first = draft("old.json")
            checks = ("--checks", "fixtures/cart-validation.json")
            cli("experience", "verify", *first, *checks)
            cli("experience", "promote", *first, "--reason", "synthetic")
            run = submit("third.json")
            def value(run):
                last = cli("run", run, "--auto")["events"][-1]
                return json.loads((root / ".axi/objects" / last["detail"]["artifact"]).read_bytes())["value"]
            self.assertEqual(value(run), 0)
            original = cli("report", "--run", run)
            compare = ("experience", "counterexample", run, "--expected", "answer.json")
            preview = blocked(3, *compare)
            self.assertEqual(preview["status"], "MISMATCH")
            changed = cli(*compare, "--approve", preview["evidence"])
            self.assertEqual(changed["status"], "QUARANTINED")
            held = submit("third.json")
            self.assertEqual(blocked(3, "run", held, "--auto")["events"][-1]["state"], "HOLD")
            new = draft("fixtures/cart-expression.json")
            verify = ("experience", "verify", *new, *checks)
            blocked(2, *verify)
            receipt = cli(*verify, "--correction", run, "answer.json")
            self.assertEqual(receipt["passed"], 5)
            cli("experience", "promote", *new, "--reason", "verified-replacement")
            ticket = cli("retry-held", held)
            follow = cli("retry-held", held, "--approve", ticket["evidence"])
            self.assertEqual(value(follow["run_id"]), 41)
            self.assertEqual(cli("report", "--run", run), original)
            self.assertEqual(cli("audit")["status"], "CLEAN")
            print("CORRECTION_ZIP", json.dumps(dict(initial=0, quarantine=changed["status"],
                  checks=receipt["passed"], corrected=41, preserved=True)), flush=True)

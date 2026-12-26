import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class SynthesisBundle(unittest.TestCase):
    def test_synthesis_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-b6705f0.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "c9e11825aba785f86a718f435086d86d748c624bae0587b42ab021afe5f02ae7")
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
            task["case"] = dict(prices=[10, 15, 22, 3], discount=6)
            (root/"third.json").write_text(json.dumps(task), encoding="utf8")
            (root/"answer.json").write_text(json.dumps({"value":44}), encoding="utf8")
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
            search = ("experience", "repair", *first, "--original", "fixtures/cart-validation.json",
                      "--correction", run, "answer.json")
            proposal = cli(*search)
            self.assertEqual((proposal["status"], proposal["eligible"]), ("PROPOSED", 1))
            created = cli(*search, "--approve", proposal["evidence"])
            self.assertEqual(created["status"], "DRAFT")
            new = (created["node"], str(created["version"]))
            check = ("experience", "verify", *new)
            blocked(2, *check, *checks, "--correction", run, "answer.json")
            expanded = json.loads((root/"fixtures/cart-validation.json").read_bytes())
            expanded.extend([[{"prices":[5,5,5],"discount":3},12],
                             [{"prices":[3],"discount":5},0],
                             [{"prices":[18,2],"discount":3},17]])
            (root/"expanded.json").write_text(json.dumps(expanded), encoding="utf8")
            receipt = cli(*check, "--checks", "expanded.json", "--correction", run, "answer.json")
            self.assertEqual(receipt["passed"],8)
            cli("experience", "promote", *new, "--reason", "verified-replacement")
            ticket = cli("retry-held", held)
            follow = cli("retry-held", held, "--approve", ticket["evidence"])
            self.assertEqual(value(follow["run_id"]), 44)
            self.assertEqual(cli("report", "--run", run), original)
            self.assertEqual(cli("audit")["status"], "CLEAN")
            print("REPAIR_ZIP", json.dumps(dict(initial=0, quarantine=changed["status"],
                  candidates=len(proposal["candidates"]), checks=receipt["passed"], corrected=44, preserved=True)), flush=True)

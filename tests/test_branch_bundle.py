import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class BranchBundle(unittest.TestCase):
    def test_branch_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-100372a.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "e05078a9c626d80d7d9e5c34467efc596b31e471ec8844f9d241cfe4a544ee67")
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
            expr["expression"] = "amount + credit if amount >= 0 else -abs(amount) - credit"
            (root/"old.json").write_text(json.dumps(expr), encoding="utf8")
            task = json.loads((root/"fixtures/cart.json").read_bytes())
            cases = json.loads((Path(__file__).resolve().parents[1] /
                                "docs/repair/v1/examples.json").read_bytes())[1]
            task["case"] = cases["source"]
            (root/"source.json").write_text(json.dumps(task), encoding="utf8")
            (root/"checks.json").write_text(json.dumps(cases["original"]), encoding="utf8")
            task["case"] = cases["counter"][0]
            (root/"third.json").write_text(json.dumps(task), encoding="utf8")
            (root/"answer.json").write_text(json.dumps({"value":13}), encoding="utf8")
            def draft(plan):
                src = submit("source.json")
                cli("run", src, "--program", plan)
                result = cli("experience", "extract", src)
                return result["node"], str(result["version"])
            def blocked(code, *args):
                child = subprocess.run([sys.executable, "-I", "axi.pyz", *args], cwd=tmp,
                                       capture_output=True, timeout=30)
                self.assertEqual(child.returncode, code, child.stderr)
                return json.loads(child.stdout) if child.stdout else None
            first = draft("old.json")
            checks = ("--checks", "checks.json")
            cli("experience", "verify", *first, *checks)
            cli("experience", "promote", *first, "--reason", "synthetic")
            run = submit("third.json")
            def value(run):
                last = cli("run", run, "--auto")["events"][-1]
                return json.loads((root / ".axi/objects" / last["detail"]["artifact"]).read_bytes())["value"]
            self.assertEqual(value(run), 17)
            original = cli("report", "--run", run)
            compare = ("experience", "counterexample", run, "--expected", "answer.json")
            preview = blocked(3, *compare)
            self.assertEqual(preview["status"], "MISMATCH")
            changed = cli(*compare, "--approve", preview["evidence"])
            self.assertEqual(changed["status"], "QUARANTINED")
            held = submit("third.json")
            self.assertEqual(blocked(3, "run", held, "--auto")["events"][-1]["state"], "HOLD")
            search = ("experience", "repair", *first, "--original", "checks.json",
                      "--correction", run, "answer.json")
            proposal = cli(*search)
            self.assertEqual((proposal["status"], proposal["eligible"]), ("PROPOSED", 1))
            created = cli(*search, "--approve", proposal["evidence"])
            self.assertEqual(created["status"], "DRAFT")
            new = (created["node"], str(created["version"]))
            check = ("experience", "verify", *new)
            blocked(2, *check, *checks, "--correction", run, "answer.json")
            expanded = json.loads((root/"checks.json").read_bytes())
            expanded.extend(cases["fresh"])
            (root/"positive.json").write_text(json.dumps(expanded), encoding="utf8")
            incomplete = blocked(3, *check, "--checks", "positive.json", "--correction", run, "answer.json")
            self.assertEqual(incomplete, dict(status="HOLD", reason="untested_conditional_arms", missing=1, total=2))
            blocked(2, "experience", "promote", *new, "--reason", "incomplete")
            expanded.append([{"amount":-23, "credit":10}, -33])
            (root/"expanded.json").write_text(json.dumps(expanded), encoding="utf8")
            receipt = cli(*check, "--checks", "expanded.json", "--correction", run, "answer.json")
            self.assertEqual(receipt["passed"],8)
            cli("experience", "promote", *new, "--reason", "verified-replacement")
            ticket = cli("retry-held", held)
            follow = cli("retry-held", held, "--approve", ticket["evidence"])
            self.assertEqual(value(follow["run_id"]), 13)
            self.assertEqual(cli("report", "--run", run), original)
            self.assertEqual(cli("audit")["status"], "CLEAN")
            print("BRANCH_ZIP", json.dumps(dict(initial=17, missing=incomplete["missing"], quarantine=changed["status"],
                  candidates=len(proposal["candidates"]), checks=receipt["passed"], corrected=13, preserved=True)), flush=True)

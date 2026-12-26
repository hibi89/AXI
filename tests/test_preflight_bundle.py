import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class PreflightBundle(unittest.TestCase):
    def test_preflight_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-62578c8.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "0bca49088885da3e0a588dae2d284e968efe07de3463e80c7c2ddba192199112")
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
            task = json.loads((root / "fixtures/cart.json").read_bytes())
            task["case"] = {"prices": [19, 24, 80], "discount": 5}
            (root / "new.json").write_text(json.dumps(task), encoding="utf8")
            held = submit("new.json")
            def blocked(*args):
                r = subprocess.run([sys.executable, "-I", "axi.pyz", *args], cwd=tmp, timeout=30,
                                   capture_output=True)
                self.assertEqual(r.returncode, 3, r.stderr)
                return json.loads(r.stdout)
            before = blocked("run", held, "--auto")
            self.assertEqual(before["events"][-1]["state"], "HOLD")
            self.assertEqual(blocked("retry-held", held)["reason"], "not_promoted")
            task["case"]["prices"] = ["invalid"]
            (root/"invalid.json").write_text(json.dumps(task), encoding="utf8")
            invalid = submit("invalid.json")
            blocked("run", invalid, "--auto")
            src = submit("fixtures/cart.json")
            cli("run", src, "--program", "fixtures/cart-expression.json")
            draft = cli("experience", "extract", src)
            node, version = draft["node"], str(draft["version"])
            cli("experience", "verify", node, version, "--checks", "fixtures/cart-validation.json")
            cli("experience", "promote", node, version, "--reason", "synthetic-cart")
            scan = cli("scan-held", "--limit", "2")
            self.assertEqual(scan["ready"], 1)
            bad, check = scan["items"]
            self.assertEqual([bad["held_id"], check["held_id"]], [invalid, held])
            self.assertEqual(bad["reason"], "input_type")
            self.assertEqual(blocked("retry-held", invalid, "--approve", "0"*64)["reason"], "input_type")
            self.assertFalse(check["check"]["semantic_check"])
            self.assertGreater(check["check"]["instructions"], 0)
            self.assertEqual(check["status"], "READY")
            self.assertEqual(check["plan"]["route"], "L2")
            self.assertEqual(blocked("retry-held", held, "--approve", "0"*64)["reason"], "refresh_required")
            args = ("retry-held", held, "--approve", check["evidence"])
            first = cli(*args)
            run = first["run_id"]
            self.assertEqual(cli(*args), dict(status="EXISTING", state="QUEUED", run_id=run))
            child = cli("run", run, "--auto", "unused")["events"]
            metrics = child[-2]["detail"]
            self.assertEqual((metrics["route"], metrics["model_calls"]), ("L2", 0))
            self.assertEqual(child[-1]["state"], "COMPLETED")
            artifact = root / ".axi/objects" / child[-1]["detail"]["artifact"]
            self.assertEqual(json.loads(artifact.read_bytes()), {"value":118})
            self.assertEqual(cli("report", "--run", held), before)
            self.assertEqual(cli("retry-held", held)["state"], "COMPLETED")
            self.assertEqual(cli("audit")["status"], "CLEAN")
            self.assertEqual(check["check"]["result_digest"], child[-1]["detail"]["artifact"])
            self.assertEqual(cli("scan-held")["ready"], 0)
            print("PREFLIGHT_ZIP", json.dumps(dict(invalid=bad["reason"], child="COMPLETED", route=metrics["route"],
                  calls=metrics["model_calls"], value=118, audit="CLEAN")), flush=True)

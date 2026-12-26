import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class RetestBundle(unittest.TestCase):
    def test_retest_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-4ec4860.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "31b3f407b6a7982cb78622a4c1369a0b89b082b7716d35cb430d1261013033f4")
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
            def draft(plan, checks):
                src = submit("fixtures/cart.json")
                cli("run", src, "--program", plan)
                body = cli("experience", "extract", src)
                name, version = body["node"], str(body["version"])
                result = cli("experience", "verify", name, version, "--checks", checks)
                self.assertEqual(result["state"], "validated")
                cli("experience", "promote", name, version, "--reason", "test")
                return name, version

            root = Path(tmp)
            first = "fixtures/cart-validation.json"
            extra = [[{"prices": [2, 3, 4], "discount": 1}, 8],
                     [{"prices": [3], "discount": 4}, 0],
                     [{"prices": [11, 2], "discount": 0}, 13]]
            bad = {"expression": "max(0,sum(prices)-discount) if len(prices)<3 else 0"}
            for name, value in (("bad.json", bad), ("new.json", extra),
                                ("combined.json", json.loads((root / first).read_bytes()) + extra[:1])):
                (root / name).write_text(json.dumps(value), encoding="utf8")
            node, v = draft("bad.json", first)
            blocked = subprocess.run([sys.executable, "-I", "axi.pyz", "experience", "revalidate",
                                      node, v, "--original", first, "--checks", "new.json"],
                                     cwd=tmp, timeout=30, capture_output=True)
            self.assertEqual(blocked.returncode, 3, blocked.stderr)
            result = json.loads(blocked.stdout)
            self.assertEqual((result["state"], result["errors"]), ("quarantined", [[0, "mismatch"]]))
            self.assertEqual(draft("fixtures/cart-expression.json", "combined.json"), (node, "2"))
            task = json.loads((root / "fixtures/cart.json").read_bytes())
            task["case"] = extra[0][0]
            (root / "case.json").write_text(json.dumps(task), encoding="utf8")
            events = cli("run", submit("case.json"), "--auto")["events"]
            self.assertEqual(events[-2]["detail"]["route"], "L2")
            self.assertEqual(events[-2]["detail"]["version"], 2)
            obj = root / ".axi/objects" / events[-1]["detail"]["artifact"]
            self.assertEqual(json.loads(obj.read_bytes()), {"value": 8})

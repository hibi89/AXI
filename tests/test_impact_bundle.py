import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class ImpactBundle(unittest.TestCase):
    def test_impact_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-1cda05a.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "b0ac5f0992dfb04eeac034a456eb8b5b692c69fbb298d8b24e7778733642e1f0")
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
            task = json.loads((root / "fixtures/cart.json").read_bytes())
            task["case"] = extra[0][0]
            (root / "case.json").write_text(json.dumps(task), encoding="utf8")
            previous = submit("case.json")
            cli("run", previous, "--auto")
            blocked = subprocess.run([sys.executable, "-I", "axi.pyz", "experience", "revalidate",
                                      node, v, "--original", first, "--checks", "new.json"],
                                     cwd=tmp, timeout=30, capture_output=True)
            self.assertEqual(blocked.returncode, 3, blocked.stderr)
            result = json.loads(blocked.stdout)
            self.assertEqual((result["state"], result["errors"]), ("quarantined", [[0, "mismatch"]]))
            self.assertEqual(draft("fixtures/cart-expression.json", "combined.json"), (node, "2"))
            events = cli("run", submit("case.json"), "--auto")["events"]
            self.assertEqual(events[-2]["detail"]["route"], "L2")
            self.assertEqual(events[-2]["detail"]["version"], 2)
            obj = root / ".axi/objects" / events[-1]["detail"]["artifact"]
            self.assertEqual(json.loads(obj.read_bytes()), {"value": 8})
            report = subprocess.run([sys.executable, "-I", "axi.pyz", "experience", "impact", node, "1"],
                                    cwd=tmp, timeout=30, capture_output=True)
            self.assertEqual(report.returncode, 3, report.stderr)
            items = json.loads(report.stdout)["items"]
            self.assertEqual([x["outcome"] for x in items], ["SAME", "CHANGED"])
            self.assertEqual(items[-1]["run_id"], previous)

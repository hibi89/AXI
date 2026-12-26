import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class ExactBundle(unittest.TestCase):
    def test_exact_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-e5bd051.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "45d4abea16c2d1f6413993a52f94d5bec0959788e301c168d1f8aa9f57d6aff9")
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

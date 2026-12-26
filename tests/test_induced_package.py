"""Repeat all cart comparisons with no operator formula supplied for version one."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

from test_carry_recovery import DRIVER
from test_induction import EXAMPLES, ROOT
from test_zero_cart import PROBE


class InducedPackage(unittest.TestCase):
    def test_induced_package(self):
        self.exercise("AXI-87e56d0.zip", "22f1a30a6040967ba192bd9c7bff52946ecf33a1820817b83a8bbe9e583f6179")

    def test_updated_induction(self):
        self.exercise("AXI-7f1c6e3.zip", "355361a4fbab25858a9f5f5f55865f3d0cad5088768b778ba42f503bfac61308", review=True)

    def exercise(self, name, checksum, review=False):
        archive = ROOT/"packaging"/name
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), checksum)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)/"규칙 학습"
        with zipfile.ZipFile(archive) as z:
            for name, digest in json.loads(z.read("manifest.json")).items():
                self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), digest)
            for name in ("axi.pyz", "fixtures/cart.json"):
                z.extract(name, home)
            validation = z.read("fixtures/cart-validation.json")

        costs = {}
        def cli(label, *args, code=0):
            start = time.perf_counter_ns()
            result = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", DRIVER, *args],
                                    cwd=home, capture_output=True, timeout=45)
            costs[label] = time.perf_counter_ns() - start
            self.assertEqual(result.returncode, code, result.stderr[-480:])
            return json.loads(result.stdout)

        train = home/"training.json"
        command = ("experience", "induce", "--spec", "fixtures/cart.json", "--examples", train.name)
        train.write_text(json.dumps(EXAMPLES), encoding="utf8")
        if review:
            ambiguous = [EXAMPLES[0], EXAMPLES[2], [dict(prices=[2,4], discount=2),4]]
            train.write_text(json.dumps(ambiguous), encoding="utf8")
            answer = cli("clarify", *command, code=3)
            self.assertEqual(answer["reason"], "ambiguous_rule")
            case = answer["next_input"]
            self.assertLess(sum(case["prices"]), case["discount"])
            self.assertNotIn("plan", answer)
            self.assertFalse((home/".axi").exists())
            train.write_text(json.dumps(EXAMPLES), encoding="utf8")
        preview = cli("preview", *command)
        self.assertEqual((preview["status"], preview["model_calls"]), ("PROPOSED", 0))
        self.assertEqual(preview["plan"]["expression"], "max(0,sum(prices)-discount)")
        accept = (*command, "--approve", preview["evidence"])
        train.write_text(json.dumps(EXAMPLES+[[dict(prices=[7,8],discount=4),11]]), encoding="utf8")
        self.assertEqual(cli("stale", *accept, code=3)["reason"], "proposal_changed")
        self.assertFalse((home/".axi").exists())
        train.write_text(json.dumps(EXAMPLES), encoding="utf8")
        draft = cli("draft", *accept)
        self.assertEqual((draft["status"], draft["version"]), ("DRAFT", 1))
        key = draft["node"]
        (home/"fixtures"/"cart-validation.json").write_bytes(validation)
        verified = cli("verify", "experience", "verify", key, "1", "--checks", "fixtures/cart-validation.json")
        self.assertEqual(verified["state"], "validated")
        cli("promote", "experience", "promote", key, "1", "--reason", "synthetic")
        exported = cli("export", "node", "export", key)
        script = PROBE.replace('initial = fixture("cart-expression")', '').replace(
            'key, path = promote(1, initial)', 'key, path = sys.argv[1], Path(sys.argv[2])')
        self.assertNotIn("cart-expression", script)
        proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", script, key, exported["file"]],
                              cwd=home, capture_output=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr[-800:])
        observation = json.loads(proc.stdout)
        self.assertEqual(len(observation["rows"]), 12)
        self.assertEqual(observation["model_calls"], 0)
        print("INDUCED", json.dumps(dict(cli_ns=costs, rule=preview["plan"], candidates=preview["candidates"],
                                        transfer=observation)), flush=True)

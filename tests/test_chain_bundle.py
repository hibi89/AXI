import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class ChainBundle(unittest.TestCase):
    def test_chain_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-ff15cc5.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "9053eb47757136641908215d80f4486a3c7e4cf2729bf9abfbf8695c16a07721")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            root = Path(tmp)
            previous = bundle.with_name("AXI-100372a.zip")
            self.assertEqual(hashlib.sha256(previous.read_bytes()).hexdigest(),
                             "e05078a9c626d80d7d9e5c34467efc596b31e471ec8844f9d241cfe4a544ee67")
            with zipfile.ZipFile(previous) as z:
                (root/"prior.pyz").write_bytes(z.read("axi.pyz"))
            case = json.loads((bundle.parents[1]/"docs/repair/v4/examples.json").read_bytes())
            def write(name, data):
                (root/name).write_text(json.dumps(data), encoding="utf8")
                return name
            cwd = root
            tool = "prior.pyz"
            def cli(*args, code=0):
                proc = subprocess.run([sys.executable, "-I", str(root/tool), *args], cwd=cwd,
                                      capture_output=True, timeout=30)
                self.assertEqual(proc.returncode, code, (args, proc.stderr, proc.stdout))
                if code == 2:
                    return json.loads(proc.stderr)
                return json.loads(proc.stdout)
            task = json.loads((root/"fixtures/cart.json").read_bytes())
            task["objective"] = task["requirements"][0]["text"] = case["id"]
            task["case"] = case["source"]
            source = cli("task", "submit", "--spec", write("source.json", task))["run_id"]
            cli("run", source, "--program", write("old.json", {"expression":case["broken"]}))
            node = cli("experience", "extract", source)["node"]
            def op(action, version, *args, code=0):
                return cli("experience", action, node, str(version), *args, code=code)
            suite = case["original"]
            base = write("suite.json", suite)
            op("verify", 1, "--checks", base)
            op("promote", 1, "--reason", "synthetic")
            op("revalidate", 1, "--original", base, "--checks", write("refresh.json", case["refresh"]))
            for v, phase in enumerate(("first", "second"), 1):
                path = write(phase+".json", case[phase])
                held = op("revalidate", v, "--original", base, "--checks", path, code=3)
                self.assertEqual(held["state"], "quarantined")
                if v == 1:
                    old = op("repair", v, "--original", base, code=3)
                    self.assertEqual(old["status"], "HOLD")
                    self.assertEqual(op("repair", v, "--original", path, code=3)["status"], "HOLD")
                    tool = "axi.pyz"
                args = ("repair", v, "--original", base, "--failed-checks", path)
                proposal = op(*args)
                self.assertEqual(proposal["status"], "PROPOSED")
                if v == 2:
                    saved = cli("snapshot", "create")
                    cwd = root / "restored"
                    cwd.mkdir()
                    restored = cli("snapshot", "restore", str(root/saved["folder"]),
                                   "--evidence", saved["evidence"], "--authority", saved["authority"],
                                   "--approve")
                    self.assertEqual(restored["status"], "BOUND")
                    args = ("repair", v, "--original", str(root/base), "--failed-checks", str(root/path))
                    stale = op(*args, "--approve", proposal["evidence"], code=2)
                    self.assertEqual(stale["error"], "ValueError")
                    fresh = op(*args)
                    self.assertNotEqual(fresh["evidence"], proposal["evidence"])
                    self.assertEqual(fresh["expression"], proposal["expression"])
                    proposal = fresh
                new = op(*args, "--approve", proposal["evidence"])
                self.assertEqual(new["version"], v+1)
                suite += case[phase] + case[phase+"Fresh"]
                receipt = op("verify", v+1, "--checks", str(root/write(base, suite)))
                self.assertEqual(receipt["passed"], len(suite))
                op("promote", v+1, "--reason", "synthetic")
            self.assertEqual(cli("audit")["status"], "CLEAN")
            print("CHAIN_ZIP", json.dumps(dict(prior=old["status"], promoted=3, checks=len(suite),
                  audit="CLEAN", restored=restored["status"], stale_rejected=True)), flush=True)

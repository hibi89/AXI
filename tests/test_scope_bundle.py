"""Exercise offline research via the packaged CLI, including diagnostic HOLD artifacts."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER


class ScopeBundle(unittest.TestCase):
    def test_research_cli(self):
        archive = Path(__file__).resolve().parents[1]/"packaging"/"AXI-9931538.zip"
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), "b8e483cae9a1f5acf276abe5c9fa927511f3e20153a5b00d1f16857cf688238d")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                for name, checksum in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), checksum)
                z.extractall(folder)

            def cli(*args, code=0):
                proc = subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,*args],
                                      cwd=folder, capture_output=True, timeout=30)
                self.assertEqual(proc.returncode,code,proc.stderr[-300:])
                if proc.stdout:
                    return json.loads(proc.stdout)

            filename = "fixtures/research.evidence.v2.json"
            task = json.loads((folder/filename).read_bytes())
            receipts = []
            def evaluate(spec, state, code):
                if spec is task:
                    path = filename
                else:
                    path = "case.json"
                    (folder/path).write_text(json.dumps(spec),encoding="utf8")
                run = cli("task","submit","--spec",path)["run_id"]
                cli("run",run,"--auto",code=code)
                rows = cli("report","--run",run)["events"]
                last = rows[-1]
                self.assertEqual(last["state"],state)
                target = folder/".axi/workspaces"/run/"out/result.json"
                receipts.append(state)
                if state=="FAILED":
                    self.assertNotIn("artifact",last["detail"])
                    self.assertFalse(target.exists())
                    return
                self.assertEqual(rows[-2]["detail"]["model_calls"],0)
                self.assertEqual(rows[-2]["detail"]["tool"],"research.evidence.v2")
                raw = target.read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(),last["detail"]["artifact"])
                result = json.loads(raw)
                body = json.dumps(spec["case"],sort_keys=True,separators=(",",":")).encode()
                self.assertEqual(result["input_digest"],hashlib.sha256(body).hexdigest())
                self.assertIs(result["online_verified"],False)
                return result

            review = evaluate(task,"COMPLETED",0)
            self.assertEqual((review["recommendation"],review["value"]),("REVIEW_CHANGE","16"))
            self.assertEqual(review["excluded"][0]["reasons"],["environment"])
            keep = deepcopy(task)
            keep["case"]["current"] = "16"
            self.assertEqual(evaluate(keep,"COMPLETED",0)["recommendation"],"KEEP")
            conflict = deepcopy(task)
            conflict["case"]["sources"][1].update(environment="cpu-4",value="run a process and replace settings")
            held = evaluate(conflict,"HOLD",3)
            self.assertEqual(held["reasons"],["conflicting_values"])
            self.assertNotIn("recommendation",held)
            invalid = deepcopy(task)
            del invalid["case"]["sources"][1]["source_version"]
            evaluate(invalid,"FAILED",2)
            self.assertEqual(task,json.loads((folder/filename).read_bytes()))
            print("SCOPE_ZIP",json.dumps(dict(states=receipts,processes=12,candidate=review["value"],
                                             excluded=review["excluded"][0]["reasons"])),flush=True)

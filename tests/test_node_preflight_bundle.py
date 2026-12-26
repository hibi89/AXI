import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER, hashes


class MovedNodes(unittest.TestCase):
    def test_node_preflight_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original, work, returned = [root/name for name in ("원래 PC", "이동 작업", "복귀 사본")]
            archive = Path(__file__).resolve().parents[1] / "packaging" / "AXI-fef6b19.zip"
            self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), "983af89313ad1308bc9bfcf5529a1ea069283e2f771fdf5e8d1722ae7d4ada47")
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                for folder in (original, work, returned):
                    z.extractall(folder)

            def cli(where, *args, code=0):
                proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", DRIVER, *args],
                                      cwd=where, timeout=40, capture_output=True)
                self.assertEqual(proc.returncode, code, proc.stderr[-300:])
                return json.loads(proc.stdout) if proc.stdout else None

            def submit(where, family):
                return cli(where,"task","submit","--spec",f"fixtures/{family}.json")["run_id"]

            def check(where, path, reason=None):
                data = cli(where, "node", "preflight", path, code=3 if reason else 0)
                self.assertEqual(data["status"], "HOLD" if reason else "MATCH")
                self.assertEqual(data.get("reason"), reason)
                self.assertEqual((data["execution"],data["model_calls"]), ("NOT_RUN",0))
                self.assertNotIn(str(where), str(data))
                return data

            cases = []
            for family in ("settlement","cart"):
                run = submit(original,family)
                program = ["--program","fixtures/cart-expression.json"] if family=="cart" else []
                probes = ["--checks","fixtures/cart-validation.json"] if family=="cart" else []
                trace = cli(original,"run",run,*program)
                node = cli(original,"experience","extract",run)["node"]
                cli(original,"experience","verify",node,"1",*probes)
                cli(original,"experience","promote",node,"1","--reason","synthetic")
                path = cli(original,"node","export",node)["file"]
                current = check(original,path)
                self.assertEqual(current["version"],1)
                target = work/(family+".axnode")
                shutil.copy2(original/path, target)
                shutil.copy2(original/(path+".axi.json"), str(target)+".axi.json")
                self.assertEqual(cli(work,"node","validate",str(target))["trust"], "UNASSESSED")
                check(work,str(target),"missing_workspace")
                self.assertFalse((work/".axi").exists())
                cases.append((family,node,path,trace["events"][-1]["detail"]["artifact"]))
            backup = cli(original,"snapshot","create")
            refs = ("--evidence",backup["evidence"],"--authority",backup["authority"])
            copied = cli(original,"snapshot","copy",backup["folder"],"--destination",str(returned),*refs,"--approve")
            saved = returned/copied["folder"]
            before = hashes(saved)
            self.assertEqual(cli(returned,"snapshot","restore",copied["folder"],*refs,"--approve")["status"],"BOUND")
            original.rename(root/"분리")
            results = {}
            for family,node,path,expected in cases:
                pending = submit(returned,family)
                prior = cli(returned,"report","--run",pending)
                match = check(returned,path)
                self.assertEqual(cli(returned,"report","--run",pending), prior)
                completed = cli(returned,"node","run",path,pending)
                self.assertEqual(completed["events"][-1]["detail"]["artifact"], expected)
                self.assertEqual(completed["events"][-2]["detail"]["model_calls"],0)
                pending = submit(returned,family)
                check(returned,path)
                cli(returned,"experience","revoke",node,"1","--reason","withdraw")
                check(returned,path,"inactive_version")
                cli(returned,"node","run",path,pending,code=2)
                event = cli(returned,"report","--run",pending)["events"][-1]
                self.assertEqual(event["state"],"HOLD")
                self.assertNotIn("artifact",event["detail"])
                results[family] = dict(profile=match["profile"], equal=True, after_revoke=event["state"],
                                       model_calls=0, empty="missing_workspace")
            self.assertEqual(hashes(saved), before)
            print("NODE_APPROVAL_ZIP", json.dumps(results), flush=True)

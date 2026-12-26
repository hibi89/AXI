"""Measure file requests on the two real approval paths with network-blocked CLIs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER


class PackagedBounded(unittest.TestCase):
    def test_approval_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for version,sha in [("old","0b7f99c3f7324fd8d3408a62b43d68d4a232702a1549002e528d41c7e0f5bd53"),
                                ("new","b4c2d52327e6be8254c1c80ab28985e7295ef8938d1f63a972cd413d9cbc05f4")]:
                ref = "2e673f8" if version=="old" else "2bec5e5"
                archive = Path(__file__).resolve().parents[1]/"packaging"/f"AXI-{ref}.zip"
                self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),sha)
                with zipfile.ZipFile(archive) as z:
                    self.assertIsNone(z.testzip())
                    for name, checksum in json.loads(z.read("manifest.json")).items():
                        self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),checksum)
                    z.extractall(root/version)
            probe = """
import atexit,json,tracemalloc
from pathlib import Path
calls = []
real = Path.open
class Read:
    def __init__(self, src):
        self.src = src
    def __enter__(self):
        return self
    def __exit__(self,*args):
        self.src.close()
    def __getattr__(self,k):
        return getattr(self.src,k)
    def read(self,n):
        data = self.src.read(n)
        calls.append([n,len(data)])
        return data
def opened(path,*a,**kw):
    src = real(path,*a,**kw)
    return Read(src) if path.name in ("backend.axnode","backend.axnode.axi.json") else src
Path.open = opened
tracemalloc.start()
def finish():
    print(json.dumps(dict(calls=calls,peak=tracemalloc.get_traced_memory()[1])),file=sys.stderr)
atexit.register(finish)
"""
            launches,measured = [],{}
            def cli(version,*args,code=0,track=False):
                harness = DRIVER.replace("axi.pyz",version+"/axi.pyz")
                if track:
                    harness = harness.replace("runpy.run_path",probe+"runpy.run_path")
                proc = subprocess.run([sys.executable,"-I","-X","utf8","-c",harness,*args],
                                      cwd=root,capture_output=True,timeout=60)
                launches.append(args[0])
                self.assertEqual(proc.returncode,code,proc.stderr[-480:])
                if track:
                    row = json.loads(proc.stderr.decode().splitlines()[-1])
                    measured[version+"_"+args[1]] = row
                    self.assertEqual(row["calls"],[[n+1 if version=="old" else s,s]
                                     for n,s in zip((64<<20,65536),sizes)])
                return json.loads(proc.stdout)
            def submit():
                return cli("old","task","submit","--spec","old/fixtures/settlement.json")["run_id"]
            seed = submit()
            artifact = cli("old","run",seed,"--auto")["events"][-1]["detail"]["artifact"]
            key = cli("old","experience","extract",seed)["node"]
            cli("old","experience","verify",key,"1")
            cli("old","experience","promote",key,"1","--reason","synthetic")
            path = cli("old","node","export",key)["file"]
            files = [root/path,root/(path+".axi.json")]
            saved = [p.read_bytes() for p in files]
            sizes = list(map(len,saved))
            approvals = []
            for version in ("old","new"):
                check = cli(version,"node","preflight",path,track=True)
                self.assertEqual((check["status"],check["model_calls"]),("MATCH",0))
                approvals.append(check)
                events = cli(version,"node","run",path,submit(),track=True)["events"]
                self.assertEqual(events[-1]["state"],"COMPLETED")
                self.assertEqual(events[-1]["detail"]["artifact"],artifact)
                self.assertEqual(events[-2]["detail"]["model_calls"],0)
                self.assertEqual(events[-2]["detail"]["route"],"AXNODE")
                self.assertEqual(saved,[p.read_bytes() for p in files])
            self.assertEqual(*approvals)
            cli("new","experience","revoke",key,"1","--reason","withdraw")
            for version in ("old","new"):
                held = cli(version,"node","preflight",path,code=3)
                self.assertEqual((held["status"],held["execution"]),("HOLD","NOT_RUN"))
            print("BOUND_ZIP",json.dumps(dict(processes=len(launches),artifact=artifact,
                  sizes=sizes,measurements=measured,withdrawn=True)),flush=True)

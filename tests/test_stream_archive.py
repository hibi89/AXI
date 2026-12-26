"""Compare actual file reads in prior and current archived CLI processes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER


class PackagedStream(unittest.TestCase):
    def test_large_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for version,sha in [("old","ff96891652c0db350f2a438f2a1234b0ca067295fb372023b9a601758dd942b5"),
                                ("new","0b7f99c3f7324fd8d3408a62b43d68d4a232702a1549002e528d41c7e0f5bd53")]:
                ref = "3fd86dc" if version=="old" else "2e673f8"
                archive = Path(__file__).resolve().parents[1]/"packaging"/f"AXI-{ref}.zip"
                self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),sha)
                with zipfile.ZipFile(archive) as z:
                    self.assertIsNone(z.testzip())
                    for name, checksum in json.loads(z.read("manifest.json")).items():
                        self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),checksum)
                    z.extractall(root/version)
            from test_stream_read import large
            target = root/"large.axnode"
            target.write_bytes(large())
            size = target.stat().st_size
            with target.open("rb") as f:
                prefix = f.read(64)
                f.seek(0)
                checksum = hashlib.file_digest(f,"sha256").hexdigest()
            meta = 64+int.from_bytes(prefix[24:32],"little")
            probe = """
from pathlib import Path
real = Path.open
calls = []
class Trace:
    def __init__(self, file):
        self.file = file
    def __enter__(self):
        return self
    def __exit__(self,*args):
        self.file.close()
    def __getattr__(self,name):
        return getattr(self.file,name)
    def read(self,n):
        data = self.file.read(n)
        calls.append(len(data))
        return data
def watch(path,*a,**kw):
    file = real(path,*a,**kw)
    return Trace(file) if path.name=="large.axnode" else file
Path.open = watch
import atexit, json
atexit.register(lambda: print(json.dumps([sum(calls),max(calls),len(calls)]),file=sys.stderr))
"""
            def cli(version, action, code=0):
                harness = DRIVER.replace("runpy.run_path",probe+"runpy.run_path").replace("axi.pyz",version+"/axi.pyz")
                proc = subprocess.run([sys.executable,"-I","-X","utf8","-c",harness,
                                      "node",action,target.name],cwd=root,capture_output=True,timeout=30)
                self.assertEqual(proc.returncode,code,proc.stderr[-320:])
                if code:
                    self.assertEqual(proc.stdout,b"")
                    return
                return json.loads(proc.stdout), json.loads(proc.stderr.decode().splitlines()[-1])
            readings = {}
            for action in ("inspect","validate"):
                old, prior = cli("old",action)
                current, reads = cli("new",action)
                self.assertEqual(old,current)
                self.assertEqual(prior,[size,size,1])
                self.assertEqual(reads[0],meta if action=="inspect" else size)
                self.assertLessEqual(reads[1],256<<10)
                if action=="validate":
                    self.assertEqual(current["envelope_sha256"],checksum)
                readings[action] = [prior,reads]
            with target.open("r+b") as file:
                file.seek(8<<20)
                file.write(b"!")
            self.assertFalse(cli("new","inspect")[0]["payloads_verified"])
            cli("new","validate",2)
            self.assertFalse((root/".axi").exists())
            print("STREAM_ZIP",json.dumps(dict(readings=readings,processes=6,
                  checksum=checksum,corrupt_rejected=True)),flush=True)

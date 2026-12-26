"""Verify current and previous v2 runs through fresh, network-blocked CLI processes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER


class PackagedReview(unittest.TestCase):
    def test_replay_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for version,sha in [("old","b8e483cae9a1f5acf276abe5c9fa927511f3e20153a5b00d1f16857cf688238d"),
                                ("new","3c7c00f1e9971dcac162baa65309fa862972c0df1da21010f2113a8155f42deb")]:
                ref = "9931538" if version=="old" else "2edc239"
                archive = Path(__file__).resolve().parents[1]/"packaging"/f"AXI-{ref}.zip"
                self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),sha)
                with zipfile.ZipFile(archive) as z:
                    self.assertIsNone(z.testzip())
                    for name, checksum in json.loads(z.read("manifest.json")).items():
                        self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),checksum)
                    z.extractall(root/version)
            launches = []
            def cli(*args, version="new", code=0):
                harness = DRIVER.replace("axi.pyz",version+"/axi.pyz")
                proc = subprocess.run([sys.executable,"-I","-X","utf8","-c",harness,*args],
                                      cwd=root,capture_output=True,timeout=30)
                launches.append(args[0])
                self.assertEqual(proc.returncode,code,proc.stderr[-320:])
                if code==2:
                    self.assertEqual(proc.stdout,b"")
                    return
                return json.loads(proc.stdout)
            spec = root/"old/fixtures/research.evidence.v2.json"
            task = json.loads(spec.read_bytes())
            old = cli("task","submit","--spec",str(spec),version="old")["run_id"]
            cli("run",old,"--auto",version="old")
            task["case"]["sources"][1]["environment"]="cpu-4"
            (root/"dispute.json").write_text(json.dumps(task),encoding="utf8")
            new = cli("task","submit","--spec","dispute.json")["run_id"]
            cli("run",new,"--auto",code=3)
            for run,code,phrase in [(old,0,"변경 검토"),(new,3,"자료 간 값 상충")]:
                before = cli("report","--run",run)
                final = before["events"][-1]["detail"]
                obj = root/".axi/objects"/final["artifact"]
                output = root/".axi/workspaces"/run/final["path"]
                saved = obj.read_bytes()
                data = cli("review-research","--run",run,code=code)
                self.assertIn(phrase,data["summary"])
                self.assertIn("온라인 최신성 미확인",data["summary"])
                self.assertEqual(data["result"],json.loads(saved))
                self.assertEqual(data["artifact"],final["artifact"])
                self.assertEqual(before,cli("report","--run",run))
                self.assertEqual(saved,obj.read_bytes())
                self.assertEqual(saved,output.read_bytes())
                if code:
                    self.assertNotIn("후보 값", data["summary"])
                output.write_bytes(b"{}")
                cli("review-research","--run",run,code=2)
                self.assertEqual(output.read_bytes(),b"{}")
                self.assertEqual(saved,obj.read_bytes())
            print("REVIEW_ZIP",json.dumps(dict(processes=len(launches),previous=True,
                  held=True, rejected=2, unchanged=True)),flush=True)

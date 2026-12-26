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


class PackagedComparison(unittest.TestCase):
    def test_compare_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for version,sha in [("old","3c7c00f1e9971dcac162baa65309fa862972c0df1da21010f2113a8155f42deb"),
                                ("new","76f94a63d410083d776835173d103efd3f9f5d916e6b352b9765252eaf2e972e")]:
                ref = "2edc239" if version=="old" else "37935a3"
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
            def run_task(code):
                (root/"input.json").write_text(json.dumps(task),encoding="utf8")
                run = cli("task","submit","--spec","input.json")["run_id"]
                cli("run",run,"--auto",code=code)
                return run
            task["case"]["as_of"] = "2027-01-02"
            expired = run_task(3)
            task["case"]["sources"][0].update(expires="2027-03-01",source_version="2027.1",value="8")
            restored = run_task(0)
            def compare(a,b,code=0):
                return cli("compare-research","--before",a,"--after",b,code=code)
            runs = (old,expired,restored)
            before = [cli("report","--run",run) for run in runs]
            first = compare(old,expired,3)
            self.assertTrue(first["date_changed"] and first["decision_changed"])
            self.assertEqual(first["edited"],[])
            self.assertEqual(first["transitions"][0]["after"],"expired")
            second = compare(expired,restored)
            self.assertFalse(second["date_changed"])
            self.assertTrue(second["decision_changed"])
            self.assertEqual(second["edited"][0]["fields"],["expires","source_version","value"])
            self.assertEqual(second["after"]["result"]["recommendation"],"KEEP")
            for run in runs:
                self.assertIn(run,first["summary"]+second["summary"])
            self.assertEqual(first["after"],second["before"])
            compare(expired,old,2)
            path = root/".axi/workspaces"/expired/"out/result.json"
            path.write_bytes(b"{}")
            compare(old,expired,2)
            compare(expired,restored,2)
            self.assertEqual(path.read_bytes(),b"{}")
            self.assertEqual(before,[cli("report","--run",run) for run in runs])
            print("COMPARE_ZIP",json.dumps(dict(processes=len(launches),order_rejected=True,
                  damaged_rejected=2, states=[r["events"][-1]["state"] for r in before])),flush=True)

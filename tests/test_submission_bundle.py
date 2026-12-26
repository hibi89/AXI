import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class SubmissionBundle(unittest.TestCase):
    def test_submission_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-9d525c2.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "b6f6d2825625ef2d6982ec915abd28f93559d82fd24d938323c2157a8e6a0f30")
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
            run = submit("fixtures/settlement.json")
            self.assertEqual(cli("run", run, "--auto")["events"][-1]["state"], "COMPLETED")
            self.assertEqual(cli("audit")["status"], "CLEAN")
            other = submit("fixtures/cart.json")
            db = sqlite3.connect(Path(tmp) / ".axi/store.sqlite")
            try:
                with db:
                    db.execute("UPDATE tasks SET spec=(SELECT spec FROM tasks WHERE id=?), "
                               "hash=(SELECT hash FROM tasks WHERE id=?) WHERE id=?", (run, run, other))
            finally:
                db.close()
            def blocked(*args):
                return subprocess.run([sys.executable, "-I", "axi.pyz", *args], cwd=tmp,
                                      capture_output=True, timeout=30)
            refused = blocked("run", other, "--auto")
            self.assertEqual(refused.returncode, 2, refused.stdout)
            events = cli("report", "--run", other)["events"]
            self.assertEqual([e["state"] for e in events], ["QUEUED"])
            checked = blocked("audit")
            self.assertEqual(checked.returncode, 3)
            self.assertEqual(json.loads(checked.stdout)["issues"],
                             [{"code": "submission_mismatch", "subject": other}])
            print("SUBMISSION_ZIP", json.dumps(dict(normal="COMPLETED", replaced="QUEUED",
                  execution_exit=refused.returncode, audit_exit=checked.returncode)), flush=True)

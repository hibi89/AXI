import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER
from test_host_resources import check_reading


class PackagedResources(unittest.TestCase):
    @unittest.skipUnless(sys.platform in ("linux","win32"), "host API")
    def test_packaged_resources(self):
        path = Path(__file__).resolve().parents[1]/"packaging"/"AXI-057e4a2.zip"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), "12954fb4267fb01288044d010ca55d4db93289822da7b6034c8d76f5bce93289")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)/"장치 점검"
            with zipfile.ZipFile(path) as z:
                for name, digest in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), digest)
                z.extractall(root)
            proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", DRIVER, "doctor"],
                                  cwd=root, capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr[-480:])
            report = json.loads(proc.stdout)
            self.assertEqual(report["model"], "NOT_RUN")
            self.assertFalse((root/".axi").exists())
            from contextlib import chdir
            with chdir(root):
                check_reading(self, report["resources"])
            print("PACKAGE_OBSERVATION", json.dumps(report["resources"]), flush=True)

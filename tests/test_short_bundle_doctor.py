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


class ShortBundleDoctor(unittest.TestCase):
    @unittest.skipUnless(sys.platform in ("linux","win32"), "host API")
    def test_short_bundle_doctor(self):
        path = Path(__file__).resolve().parents[1]/"packaging"/"AXI-2a03b84.zip"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), "ddc3b06c7c11ed82ed97d330251916e76271b69cfcb8712b426dbb861a80010a")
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
            print("SHORT_BASIC", json.dumps(report["resources"]), flush=True)

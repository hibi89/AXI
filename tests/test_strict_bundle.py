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


class StrictDoctor(unittest.TestCase):
    @unittest.skipUnless(sys.platform in ("linux","win32"), "host API")
    def test_strict_bundle(self):
        path = Path(__file__).resolve().parents[1]/"packaging"/"AXI-42ddbe3.zip"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), "b291a6bf6b5285ec73df3aecaa9982a900d2dd59e0a0196a2cb89b55b8d400fb")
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
            print("STRICT_ZIP", json.dumps(report["resources"]), flush=True)

    @unittest.skipUnless(sys.platform == "win32", "Windows desktop")
    def test_fixed_lesson(self):
        from test_lesson_ui import lesson
        lesson(self, ("AXI-42ddbe3.zip","b291a6bf6b5285ec73df3aecaa9982a900d2dd59e0a0196a2cb89b55b8d400fb"))

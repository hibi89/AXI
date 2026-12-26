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
            proc = legacy_doctor(self, root)
            self.assertEqual(proc.returncode, 0, proc.stderr[-480:])
            report = json.loads(proc.stdout)
            self.assertEqual(report["model"], "NOT_RUN")
            self.assertFalse((root/".axi").exists())
            from contextlib import chdir
            with chdir(root):
                check_reading(self, report["resources"])
            print("PACKAGE_OBSERVATION", json.dumps(report["resources"]), flush=True)


# Pin the old behavior before comparing the corrected package under the unchanged hook.
def legacy_doctor(case, root):
    driver = DRIVER.replace("os._exit(98)", "print(event, file=sys.stderr, flush=True); os._exit(98)")
    def execute(code):
        return subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", code, "doctor"],
                              cwd=root, capture_output=True, timeout=30)
    proc = execute(driver)
    if sys.platform == "win32" and proc.returncode == 98:
        case.assertEqual(proc.stderr.strip(), b"socket.gethostname")
        case.assertFalse(proc.stdout)
        case.assertFalse((root/".axi").exists())
        print("LEGACY_DOCTOR", json.dumps(dict(blocked="socket.gethostname")), flush=True)
        # Old immutable ZIP only. Supply a synthetic name to test remaining fields.
        proc = execute("import socket; socket.gethostname = lambda: 'synthetic-only'\n" + driver)
        if proc.returncode == 98:
            case.assertEqual(proc.stderr.strip(), b"subprocess.Popen")
            case.assertFalse(proc.stdout)
            print("LEGACY_PLATFORM", json.dumps(dict(blocked="subprocess.Popen")), flush=True)
            # Only the two fixed historical archives take this branch.
            proc = execute("import platform; platform.system = lambda: 'Windows'\n" + driver)
        case.assertNotIn(b"synthetic-only", proc.stdout)
    return proc


class SourceDoctor(unittest.TestCase):
    @unittest.skipUnless(sys.platform in ("linux","win32"), "host API")
    def test_strict_source_doctor(self):
        src = Path(__file__).resolve().parents[1]/"src"
        code = DRIVER.replace('runpy.run_path("axi.pyz", run_name="__main__")',
                              'sys.path.insert(0,sys.argv.pop(1)); runpy.run_module("axi",run_name="__main__")')
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", code, str(src), "doctor"],
                                  cwd=root, capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr[-480:])
            report = json.loads(proc.stdout)
            self.assertEqual(report["system"], "Windows" if sys.platform == "win32" else "Linux")
            self.assertEqual(report["model"], "NOT_RUN")
            self.assertFalse((root/".axi").exists())
            from contextlib import chdir
            with chdir(root):
                check_reading(self, report["resources"])
            print("STRICT_SOURCE", json.dumps(report["resources"]), flush=True)

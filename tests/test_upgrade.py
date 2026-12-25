import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

PACKAGES = Path(__file__).resolve().parents[1] / "packaging"


class Upgrade(unittest.TestCase):
    def test_archive(self):
        path = PACKAGES / "AXI-7831e67.zip"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "a70aa344c04b15077d45b88b8b8445ef7f306b03c1c667c8f239810176d15a65")
        with zipfile.ZipFile(path) as z:
            self.assertIsNone(z.testzip())
            for name, sha in json.loads(z.read("manifest.json")).items():
                self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)

    @unittest.skipUnless(os.name == "nt", "Windows PowerShell upgrade")
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            home = base / "AXI"
            def install(version):
                dest = base / version
                with zipfile.ZipFile(PACKAGES / ("AXI-" + version + ".zip")) as z:
                    z.extractall(dest)
                invoke(dest, "Install")
                return dest
            def invoke(folder, action):
                return subprocess.check_output(
                    ["powershell.exe", "-NoProfile", "-NonInteractive", "-File", "operate.ps1",
                     action, "-HomeDir", home], cwd=folder, timeout=45)
            def cli(*args):
                sha = (home / "active.txt").read_text()
                return json.loads(subprocess.check_output(
                    [os.sys.executable, "-I", home / (sha + ".pyz"), *args], cwd=home, timeout=30))
            original = install("d8f60e0")
            task = original / "fixtures" / "settlement.json"
            run = cli("task", "submit", "--spec", task)["run_id"]
            before = cli("run", run)
            old = (home / "active.txt").read_text()
            current = install("7831e67")
            self.assertNotEqual((home / "active.txt").read_text(), old)
            self.assertEqual(before, cli("report", "--run", run))
            self.assertIn(b"AXI_DEMO_OK", invoke(current, "Demo"))
            invoke(current, "Rollback")
            self.assertEqual((home / "active.txt").read_text(), old)
            self.assertEqual(before, cli("report", "--run", run))
            self.assertIn(b"AXI_DEMO_OK", invoke(original, "Demo"))

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class Bundle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "합성 test"
        self.root.mkdir()
        archive = self.root / "AXI.zip"
        subprocess.run([sys.executable, "-I", ROOT / "packaging/build.py", archive], check=True)
        with zipfile.ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            z.extractall(self.root)
        self.hashes = json.loads((self.root / "manifest.json").read_text())

    def test_clean_launch(self):
        print("BUNDLE_MANIFEST", json.dumps(self.hashes, sort_keys=True))
        for name, expected in self.hashes.items():
            self.assertEqual(hashlib.sha256((self.root / name).read_bytes()).hexdigest(), expected)
        def cli(*args):
            return json.loads(subprocess.check_output(
                [sys.executable, "-I", "axi.pyz", *args], cwd=self.root, timeout=20))
        self.assertTrue(cli("doctor")["offline"])
        run = cli("task", "submit", "--spec", "fixtures/settlement.json")["run_id"]
        self.assertEqual(cli("run", run)["events"][-1]["state"], "COMPLETED")
        self.assertEqual(cli("report", "--run", run)["run_id"], run)

    @unittest.skipUnless(os.name == "nt", "PowerShell 5.1 only")
    def test_install(self):
        home = self.root / "operating"
        def invoke(action):
            return subprocess.check_output(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-File", "operate.ps1",
                 action, "-HomeDir", home], cwd=self.root, timeout=30, stderr=None)
        self.assertIn(b"Verified", invoke("Verify"))
        invoke("Install")
        invoke("Install")
        self.assertIn(b"offline", invoke("Doctor"))
        self.assertIn(b"AXI_DEMO_OK", invoke("Demo"))
        previous = b"test version pointer only"
        sha = hashlib.sha256(previous).hexdigest()
        (home / (sha + ".pyz")).write_bytes(previous)
        (home / "previous.txt").write_text(sha)
        invoke("Rollback")
        self.assertEqual((home / "active.txt").read_text(), sha)
        invoke("Rollback")
        self.assertIn(b"AXI_DEMO_OK", invoke("Demo"))
        invoke("Uninstall")
        self.assertFalse((home / "active.txt").exists())
        self.assertTrue((home / ".axi/store.sqlite").exists())

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class AtomicBundle(unittest.TestCase):
    def test_atomic_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-db8f532.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "be8fb12d2381cccb2462a613866389969a15bb166a7e034bff2ff1e50ac322f6")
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
            receipt = cli("snapshot", "create")
            original = Path(tmp)
            target = tempfile.TemporaryDirectory()
            self.addCleanup(target.cleanup)
            tmp = target.name
            root = Path(tmp)
            shutil.copytree(original / receipt["folder"], root / "backup")
            shutil.copy2(original / "axi.pyz", root / "axi.pyz")
            refs = ["backup", "--evidence", receipt["evidence"], "--authority", receipt["authority"]]
            stop = """
import sys, os
sys.path.insert(0, 'axi.pyz')
from axi import storage
from axi.__main__ import main
point = sys.argv[1]
copy, bind, move = storage._copy_checked, storage._bind_copy, storage._publish_workspace
def interrupt_copy(path, target=None):
    result = copy(path, target)
    if target is not None:
        os._exit(71)
    return result
def interrupt_binding(db, *args):
    bind(db, *args)
    if db.in_transaction:
        os._exit(72)
def interrupt_move(stage, root):
    move(stage, root)
    os._exit(73)
if point == 'copy':
    storage._copy_checked = interrupt_copy
elif point == 'binding':
    storage._bind_copy = interrupt_binding
else:
    storage._publish_workspace = interrupt_move
main(['snapshot', 'restore', *sys.argv[2:], '--approve'])
"""
            exits = []
            for point, expected in (("copy", 71), ("binding", 72), ("published", 73)):
                child = subprocess.run([sys.executable, "-I", "-c", stop, point, *refs], cwd=tmp, timeout=30)
                self.assertEqual(child.returncode, expected)
                exits.append(child.returncode)
                self.assertEqual((root / ".axi").exists(), point == "published")
                self.assertEqual(cli("snapshot", "verify", *refs)["status"], "VERIFIED")
            current = cli("authority")
            self.assertEqual(current["status"], "CURRENT")
            self.assertNotEqual(current["authority"], receipt["authority"])
            self.assertEqual(current["generation"], 2)
            self.assertEqual(cli("report", "--run", run)["events"][-1]["state"], "QUEUED")
            final = cli("run", run, "--auto")["events"][-1]
            self.assertEqual(final["state"], "COMPLETED")
            self.assertEqual(cli("audit")["status"], "CLEAN")
            print("ATOMIC_ZIP", json.dumps(dict(exits=exits, generation=current["generation"],
                  state=final["state"], audit="CLEAN")), flush=True)

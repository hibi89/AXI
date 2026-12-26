"""Test the labeling workflow against the real Tk workbench."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def lesson(case, archive=None):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)/"가르치기"
        folder.mkdir()
        target = ROOT/"src"
        if archive:
            name, sha = archive
            path = ROOT/"packaging"/name
            case.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), sha)
            with zipfile.ZipFile(path) as z:
                for item, digest in json.loads(z.read("manifest.json")).items():
                    case.assertEqual(hashlib.sha256(z.read(item)).hexdigest(), digest)
                z.extractall(folder)
            target = folder/"axi.pyz"
        else:
            (folder/"fixtures").mkdir()
            for name in ("cart.json", "cart-validation.json"):
                shutil.copyfile(ROOT/"fixtures"/name, folder/"fixtures"/name)
        probe = ROOT/"tests"/"lesson_probe.py"
        proc = subprocess.run([sys.executable, "-I", "-X", "utf8", str(probe), str(target)],
                              capture_output=True, cwd=folder, timeout=60)
        case.assertEqual(proc.returncode, 0, proc.stderr[-1100:])
        result = json.loads(proc.stdout)
        case.assertEqual(result["totals"], [0,27])
        case.assertEqual(result["examples"], 4)
        print("LESSON_UI", json.dumps(dict(archive=bool(archive), **result)), flush=True)


@unittest.skipUnless(sys.platform == "win32", "Windows desktop")
class Lesson(unittest.TestCase):
    def test_lesson_source(self):
        lesson(self)

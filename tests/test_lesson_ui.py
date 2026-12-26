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

    def test_lesson_archive(self):
        lesson(self, ("AXI-85bb56c.zip", "603b652f0f6daa2f7a1656ee9f8daf84aa6020d114b14ffb7d629cd51b7d6d6a"))


from test_carry_recovery import DRIVER
from test_host_resources import check_reading


class LessonBundle(unittest.TestCase):
    @unittest.skipUnless(sys.platform in ("linux","win32"), "host API")
    def test_lesson_cli(self):
        path = Path(__file__).resolve().parents[1]/"packaging"/"AXI-85bb56c.zip"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), "603b652f0f6daa2f7a1656ee9f8daf84aa6020d114b14ffb7d629cd51b7d6d6a")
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
            print("LESSON_OBSERVATION", json.dumps(report["resources"]), flush=True)

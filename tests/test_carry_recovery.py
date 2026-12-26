"""Synthetic recovery from a separate folder. No physical media or user files."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile


DRIVER = """
import os, runpy, sys
def offline(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system"):
        os._exit(98)
sys.addaudithook(offline)
runpy.run_path("axi.pyz", run_name="__main__")
"""


def hashes(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file()}


class Carry(unittest.TestCase):
    def test_portable_recovery(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        source, medium, dest = [base / name for name in ("원본 폴더", "이동 사본", "복구 위치")]
        medium.mkdir()
        archive = Path(__file__).resolve().parents[1] / "packaging" / "AXI-1c5f2cf.zip"
        def unpack(path, target):
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                             "2aeae9fa41a13845974bcf67fb289972e8770ea513b30ae165567648e7b71f7a")
            with zipfile.ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(target)

        def cli(where, *args, code=0):
            proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", DRIVER, *args],
                                  cwd=where, timeout=45, capture_output=True)
            self.assertEqual(proc.returncode, code, proc.stderr[-300:])
            return json.loads(proc.stdout)

        def basic(where):
            data = cli(where, "kit-check")
            self.assertEqual((data["status"], data["model_calls"]), ("BASIC_ONLY", 0))
            self.assertEqual(sum(x["status"] == "PASS" for x in data["checks"].values()), 5)

        def submit():
            return cli(source, "task", "submit", "--spec", "fixtures/settlement.json")["run_id"]

        unpack(archive, source)
        basic(source)
        old = submit()
        first = cli(source, "run", old)
        pending = submit()
        note = "예비 열쇠.txt"
        text = "동쪽 예비 열쇠는 7번 서랍에 있다."
        (source/note).write_text(text, encoding="utf8")
        question = ("ask", "--text", note, "--question", "동쪽 예비 열쇠는 어디에 있나요?")
        answer = cli(source, *question)
        self.assertEqual(answer["excerpts"][0]["text"], text)
        snapshot = cli(source, "snapshot", "create")
        self.assertEqual(snapshot["status"], "CREATED")
        refs = ("--evidence", snapshot["evidence"], "--authority", snapshot["authority"])
        shutil.copy2(archive, medium/archive.name)
        shutil.copytree(source/snapshot["folder"], medium/"backup")
        shutil.copy2(source/note, medium/note)
        original, expected = hashes(source), hashes(medium)
        detached = base/"분리됨"
        source.rename(detached)
        unpack(medium/archive.name, dest)
        basic(dest)
        self.assertFalse((dest/".axi").exists())
        shutil.copytree(medium/"backup", dest/"changed")
        (dest/"changed/data/extra.txt").write_bytes(b"extra")
        blocked = cli(dest, "snapshot", "restore", "changed", *refs, "--approve", code=3)
        self.assertEqual(blocked["reason"], "snapshot_contents_changed")
        self.assertFalse((dest/".axi").exists())
        shutil.copytree(medium/"backup", dest/"backup")
        self.assertEqual(cli(dest, "snapshot", "verify", "backup", *refs)["status"], "VERIFIED")
        start = time.perf_counter_ns()
        restored = cli(dest, "snapshot", "restore", "backup", *refs, "--approve")
        elapsed = time.perf_counter_ns()-start
        self.assertEqual(restored["status"], "BOUND")
        self.assertNotEqual(restored["authority"], snapshot["authority"])
        self.assertEqual(cli(dest, "report", "--run", old), first)
        events = cli(dest, "run", pending)["events"]
        self.assertEqual(sum(x["state"] == "COMPLETED" for x in events), 1)
        self.assertEqual(events[-1]["detail"]["artifact"], first["events"][-1]["detail"]["artifact"])
        shutil.copy2(medium/note, dest/note)
        again = (*question, "--recheck", answer["input_receipt"])
        checked = cli(dest, *again)
        self.assertTrue(checked["rechecked"])
        self.assertEqual(checked["excerpts"], answer["excerpts"])
        (dest/note).write_text(text.replace("7", "8"), encoding="utf8")
        changed = cli(dest, *again, code=3)
        self.assertEqual((changed["reason"], changed["excerpts"]), ("inputs_changed", []))
        self.assertEqual(original, hashes(detached))
        self.assertEqual(expected, hashes(medium))
        print("CARRY_ZIP", json.dumps(dict(files=len(expected), restore_ns=elapsed, basic_passes=2,
                                          restored=restored["status"], changed=changed["reason"],
                                          tamper=blocked["reason"], physical_usb="NOT_RUN")), flush=True)

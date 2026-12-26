"""Exercise an approved operation and its withdrawal across two offline moves."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER, hashes


class Continuity(unittest.TestCase):
    def test_offline_two_moves(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        archive = Path(__file__).resolve().parents[1]/"packaging"/"AXI-2bec5e5.zip"
        source, dest, final, medium = (base/name for name in ("처음", "두 번째", "마지막", "사본"))
        medium.mkdir()
        shutil.copy2(archive, medium/archive.name)
        calls = []

        def start(where):
            path = medium/archive.name
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                             "b4c2d52327e6be8254c1c80ab28985e7295ef8938d1f63a972cd413d9cbc05f4")
            with zipfile.ZipFile(path) as z:
                for name, digest in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), digest)
                z.extractall(where)

        def cli(where, *args, code=0):
            proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", DRIVER, *args],
                                  cwd=where, timeout=60, capture_output=True)
            calls.append(args[0])
            self.assertEqual(proc.returncode, code, (args[:2], proc.stderr[-300:], proc.stdout[-300:]))
            return json.loads(proc.stdout)

        start(source)
        task = ("task", "submit", "--spec", "fixtures/settlement.json")
        seed = cli(source, *task)["run_id"]
        artifact = cli(source, "run", seed, "--auto")["events"][-1]["detail"]["artifact"]
        key = cli(source, "experience", "extract", seed)["node"]
        cli(source, "experience", "verify", key, "1")
        cli(source, "experience", "promote", key, "1", "--reason", "synthetic")
        exported = cli(source, "node", "export", key)["file"]
        path = "backend.axnode"
        for suffix in ("", ".axi.json"):
            shutil.copy2(source/(exported+suffix), source/(path+suffix))
        pending = cli(source, *task)["run_id"]
        note = "안내 문서.txt"
        line = "동쪽 예비 열쇠는 7번 서랍에 있다."
        (source/note).write_text(line, encoding="utf8")
        ask = ("ask", "--text", note, "--question", "동쪽 예비 열쇠는 어디에 있나요?")
        answer = cli(source, *ask)
        self.assertEqual(answer["excerpts"][0]["text"], line)
        again = (*ask, "--recheck", answer["input_receipt"])
        files = (note, path, path+".axi.json")
        for name in files:
            (medium/name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source/name, medium/name)

        def prepare(where, target, label):
            snap = cli(where, "snapshot", "create")
            self.assertEqual(snap["status"], "CREATED")
            shutil.copytree(where/snap["folder"], medium/label)
            saved = hashes(where), hashes(medium)
            detached = base/("분리"+label)
            where.rename(detached)
            start(target)
            for name in files:
                (target/name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(medium/name, target/name)
            shutil.copytree(medium/label, target/"backup")
            return snap, detached, saved

        def restore(where, snap, auth, code=0):
            return cli(where, "snapshot", "restore", "backup", "--evidence", snap["evidence"],
                       "--authority", auth, "--approve", code=code)

        check = ("node", "preflight", path)
        first, old, saved = prepare(source, dest, "one")
        lone = cli(dest, *check, code=3)
        self.assertEqual((lone["reason"], lone["execution"]), ("missing_workspace", "NOT_RUN"))
        bound = restore(dest, first, first["authority"])
        self.assertEqual(bound["status"], "BOUND")
        self.assertNotEqual(bound["authority"], first["authority"])
        self.assertEqual(cli(dest, *again)["excerpts"], answer["excerpts"])
        match = cli(dest, *check)
        self.assertEqual((match["status"], match["model_calls"]), ("MATCH", 0))
        events = cli(dest, "node", "run", path, pending)["events"]
        self.assertEqual((events[-1]["state"], events[-1]["detail"]["artifact"]), ("COMPLETED", artifact))
        decision = events[-2]["detail"]
        self.assertEqual((decision["route"], decision["model_calls"]), ("AXNODE", 0))
        cli(dest, "experience", "revoke", key, "1", "--reason", "withdraw")
        self.assertEqual((hashes(old), hashes(medium)), saved)

        second, moved, copy = prepare(dest, final, "two")
        stale = restore(final, second, first["authority"], code=3)
        self.assertEqual(stale["reason"], "authority_mismatch")
        self.assertFalse((final/".axi").exists())
        current = restore(final, second, second["authority"])
        self.assertEqual(current["status"], "BOUND")
        self.assertNotEqual(current["authority"], second["authority"])
        held = cli(final, *check, code=3)
        self.assertEqual((held["reason"], held["execution"]), ("inactive_version", "NOT_RUN"))
        self.assertEqual(cli(final, *again)["excerpts"], answer["excerpts"])
        (final/note).write_text(line.replace("7", "8"), encoding="utf8")
        changed = cli(final, *again, code=3)
        self.assertEqual((changed["reason"], changed["excerpts"]), ("inputs_changed", []))
        self.assertEqual((hashes(moved), hashes(medium)), copy)
        self.assertEqual(hashes(old), saved[0])
        print("CONTINUITY", json.dumps(dict(processes=len(calls), artifact=artifact,
              lone=lone["reason"], route=decision["route"], model_calls=decision["model_calls"],
              stale=stale["reason"], revoked=held["reason"], changed=changed["reason"])), flush=True)

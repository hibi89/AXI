"""Trusted, synthetic cold backup drill. No external devices, downloads or real user files."""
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

ARCHIVE = Path(__file__).resolve().parents[1] / "packaging" / "AXI-43c37f8.zip"
DRIVER = """
import os, sys
def offline(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system"):
        os._exit(98)
sys.addaudithook(offline)
sys.path.insert(0, os.path.abspath("axi.pyz"))
if sys.argv[1] == "interrupt":
    import axi.graph as graph
    gate = graph.gate
    def stop(db, run):
        gate(db, run)
        if db.execute("SELECT COUNT(*) FROM checkpoints WHERE run=?", (run,)).fetchone() == (1,):
            os._exit(62)
    graph.gate = stop
    del sys.argv[1]
from axi.__main__ import main
sys.exit(main())
"""


def hashes(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file()}


class OfflineRecovery(unittest.TestCase):
    def test_cold_copy_and_resume(self):
        self.drill(ARCHIVE, "0533b27dc7e3ac20134c6aec2bc80c40b87a17c76e8c23bfaceac02bcda00f7e", False)

    def test_bound_copy_and_resume(self):
        self.drill(ARCHIVE.with_name("AXI-755c1fe.zip"), "dea4883947b7555fac568fe76f05f509f48c44420e4568881308b407b8c4326a", True)

    def drill(self, path, checksum, bound):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        source, backup, target = base / "source", base / "backup", base / "restored"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), checksum)
        with zipfile.ZipFile(path) as archive:
            archive.extractall(source)
            archive.extractall(target)

        def cli(where, *args, code=0):
            proc = subprocess.run([sys.executable, "-I", "-c", DRIVER, *args],
                                  cwd=where, timeout=25, capture_output=True)
            self.assertEqual(proc.returncode, code, proc.stderr[-400:])
            if proc.stdout:
                return json.loads(proc.stdout)

        def submit(where, spec):
            return cli(where, "task", "submit", "--spec", "fixtures/" + spec + ".json")["run_id"]

        run = submit(source, "settlement")
        first = cli(source, "run", run)
        name = cli(source, "experience", "extract", run, "--strategy", "compact.v2")["node"]
        cli(source, "experience", "verify", name, "1")
        cli(source, "experience", "promote", name, "1", "--reason", "synthetic")
        package = cli(source, "node", "export", name)["file"]
        if bound:
            authority = cli(source, "authority")["authority"]
        pending = submit(source, "settlement")
        cli(source, "interrupt", "node", "run", package, pending, code=62)
        # The worker exited. Copy the complete store including any uncheckpointed WAL.
        shutil.copytree(source / ".axi", backup)
        expected = hashes(backup)
        self.assertEqual(expected, hashes(source / ".axi"))
        source.rename(base / "disconnected")
        start = time.perf_counter_ns()
        shutil.copytree(backup, target / ".axi")
        self.assertEqual(expected, hashes(target / ".axi"))
        if bound:
            held = cli(target, "node", "run", package, pending, "--resume", code=3)
            self.assertEqual(held["reason"], "workspace_moved")
            moved = cli(target, "restore", "--authority", authority, "--approve")
            self.assertNotEqual(moved["authority"], authority)
            self.assertEqual(moved["generation"], 2)
        self.assertEqual(cli(target, "report", "--run", run), first)
        info = cli(target, "experience", "details", name, "1")
        self.assertEqual(info["version"]["status"], "promoted")
        self.assertEqual(cli(target, "node", "validate", package)["trust"], "UNASSESSED")
        resumed = cli(target, "node", "run", package, pending, "--resume")["events"]
        duration = time.perf_counter_ns() - start
        self.assertEqual([s["restored"] for s in resumed[-2]["detail"]["steps"]], [True, False, False])
        self.assertEqual(resumed[-1]["detail"]["artifact"], first["events"][-1]["detail"]["artifact"])
        self.assertEqual(sum(x["state"] == "COMPLETED" for x in resumed), 1)
        self.assertEqual(cli(target, "run", submit(target, "qa.python"))["events"][-1]["state"], "COMPLETED")
        self.assertEqual(cli(target, "run", submit(target, "research.evidence"))["events"][-1]["state"], "HOLD")
        unresolved = submit(target, "cart")
        cli(target, "run", unresolved, code=2)
        self.assertEqual(cli(target, "report", "--run", unresolved)["events"][-1]["state"], "HOLD")
        cli(target, "experience", "revoke", name, "1", "--reason", "withdraw")
        refused = submit(target, "settlement")
        cli(target, "node", "run", package, refused, code=2)
        self.assertEqual(cli(target, "report", "--run", refused)["events"][-1]["state"], "HOLD")
        self.assertEqual(hashes(backup), expected)
        print("BOUND_RESTORE_NS" if bound else "COLD_RESTORE_NS", duration, "FILES", len(expected))

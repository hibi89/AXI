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

from test_carry_recovery import DRIVER, hashes


class RoundTrip(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original, work, returned = [root/name for name in ("원래 PC", "이동 작업", "복귀 사본")]
            archive = Path(__file__).resolve().parents[1] / "packaging" / "AXI-6ce4908.zip"
            self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), "59577cce895586d27f11154aa7587a2693911e23a55711d6ccb88ca71395ff27")
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                for folder in (original, work, returned):
                    z.extractall(folder)

            def cli(where, *args, code=0):
                proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", DRIVER, *args],
                                      cwd=where, timeout=40, capture_output=True)
                self.assertEqual(proc.returncode, code, proc.stderr[-300:])
                return json.loads(proc.stdout)

            def refs(snapshot):
                return ("--evidence", snapshot["evidence"], "--authority", snapshot["authority"])

            def transfer(source, target, snapshot):
                shutil.copytree(source/snapshot["folder"], target/"backup")
                proof = hashes(target/"backup")
                self.assertEqual(cli(target, "snapshot", "verify", "backup", *refs(snapshot))["status"], "VERIFIED")
                start = time.perf_counter_ns()
                data = cli(target, "snapshot", "restore", "backup", *refs(snapshot), "--approve")
                duration = time.perf_counter_ns()-start
                self.assertEqual(data["status"], "BOUND")
                self.assertNotEqual(data["authority"], snapshot["authority"])
                self.assertEqual(proof, hashes(target/"backup"))
                return duration, data["generation"]

            submit = ("task", "submit", "--spec", "fixtures/settlement.json")
            pending = cli(original, *submit)["run_id"]
            outbound = cli(original, "snapshot", "create")
            depart = ("snapshot", "departure-check", *refs(outbound))
            elapsed, generation = transfer(original, work, outbound)
            first = cli(work, "run", pending)
            self.assertEqual(first["events"][-1]["state"], "COMPLETED")
            incoming = cli(work, "snapshot", "create")
            checks = []
            for _ in range(2):
                start = time.perf_counter_ns()
                result = cli(original, *depart)
                checks.append(time.perf_counter_ns()-start)
                self.assertEqual(result["status"], "UNCHANGED")
                self.assertEqual(set(result), {"status","files"})
            self.assertFalse(list(original.glob("AXI-compare-*")))
            copy = work/incoming["folder"]
            collision = cli(original, "snapshot", "restore", str(copy), *refs(incoming), "--approve", code=3)
            self.assertEqual(collision["reason"], "workspace_exists")
            extra = original/".axi/extra.txt"
            extra.write_bytes(b"new")
            self.assertEqual(cli(original, *depart, code=3)["reason"], "departure_contents_mismatch")
            extra.unlink()
            self.assertEqual(cli(original, *depart)["status"], "UNCHANGED")
            cli(original, *submit)
            self.assertEqual(cli(original, "authority")["authority"], outbound["authority"])
            conflict = cli(original, *depart, code=3)
            self.assertEqual(conflict, dict(status="HOLD", reason="departure_contents_mismatch"))
            original_before = hashes(original)
            back, next_generation = transfer(work, returned, incoming)
            self.assertEqual(next_generation, generation+1)
            self.assertEqual(cli(returned, "report", "--run", pending), first)
            self.assertEqual(cli(returned, "kit-check")["status"], "BASIC_ONLY")
            self.assertEqual(original_before, hashes(original))
            print("RETURN_ZIP", json.dumps(dict(out_ns=elapsed, back_ns=back, compare_ns=checks,
                                                generations=[generation,next_generation],
                                                conflict=conflict["reason"], existing=collision["reason"],
                                                report_equal=True, physical_usb="NOT_RUN")), flush=True)

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER, hashes


class InterruptCopy(unittest.TestCase):
    def test_copy_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original, fallback, returned = [root/name for name in ("원래 PC", "이동 작업", "복귀 사본")]
            archive = Path(__file__).resolve().parents[1] / "packaging" / "AXI-1028b53.zip"
            self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), "2217ac27055dce0945683ee5ea19867358e123eb134b471ea9209da1973332ee")
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                for folder in (original, fallback, returned):
                    z.extractall(folder)

            media = root/"새 매체"
            media.mkdir()
            driver = DRIVER.split("runpy.run_path")[0] + """
sys.path.insert(0, os.path.abspath("axi.pyz"))
from axi import storage
from axi.__main__ import main
mode = sys.argv.pop(1)
publish = storage._publish_workspace
def stop(stage, final):
    if mode == "ready":
        os._exit(72)
    publish(stage, final)
    if mode == "published":
        os._exit(73)
if mode == "writing":
    sync = os.fsync
    def cut(fd):
        sync(fd)
        os._exit(71)
    os.fsync = cut
storage._publish_workspace = stop
sys.exit(main())
"""
            def cli(where, *args, code=0, mode=None):
                prefix = [driver, mode] if mode else [DRIVER]
                proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", *prefix, *args],
                                      cwd=where, timeout=40, capture_output=True)
                self.assertEqual(proc.returncode, code, proc.stderr[-300:])
                if code not in (2,71,72,73):
                    return json.loads(proc.stdout)

            def refs(info):
                return ("--evidence", info["evidence"], "--authority", info["authority"])

            def copy(info, **kwargs):
                return cli(original, "snapshot", "copy", info["folder"], "--destination", str(media),
                           *refs(info), "--approve", **kwargs)

            submit = ("task", "submit", "--spec", "fixtures/settlement.json")
            run = cli(original, *submit)["run_id"]
            first = cli(original, "run", run)
            old = cli(original, "snapshot", "create")
            cli(original, "snapshot", "copy", old["folder"], "--destination", str(media),
                *refs(old), code=2)
            self.assertFalse(list(media.iterdir()))
            stable = media/copy(old)["folder"]
            baseline = hashes(stable)
            pending = cli(original, *submit)["run_id"]
            current = cli(original, "snapshot", "create")
            source = hashes(original/current["folder"])
            self.assertNotEqual(source, baseline)
            crashes = {}
            for mode, code in (("writing",71), ("ready",72), ("published",73)):
                before = set(media.iterdir())
                copy(current, mode=mode, code=code)
                created, = set(media.iterdir())-before
                state = hashes(created)
                self.assertEqual(hashes(stable), baseline)
                self.assertEqual(hashes(original/current["folder"]), source)
                if mode != "published":
                    self.assertTrue(created.name.startswith("AXI-copying-"))
                    self.assertEqual(state == source, mode == "ready")
                    hold = cli(returned, "snapshot", "restore", str(created), *refs(current),
                               "--approve", code=3)
                    self.assertEqual(hold["reason"], "incomplete_transfer")
                    self.assertFalse((returned/".axi").exists())
                else:
                    self.assertTrue(created.name.startswith("AXI-backup-"))
                    self.assertEqual(source, state)
                    check = cli(returned, "snapshot", "verify", str(created), *refs(current))
                    self.assertEqual(check["status"], "VERIFIED")
                crashes[mode] = dict(exit=code, files=len(state), published=mode=="published")
            prior = hashes(media)
            retry = copy(current)
            self.assertEqual(retry["status"], "COPIED")
            new = media/retry["folder"]
            self.assertEqual(source, hashes(new))
            self.assertEqual(prior, {p:h for p,h in hashes(media).items() if not p.startswith(new.name+"/")})
            for where, folder, info in ((fallback,stable,old), (returned,new,current)):
                restored = cli(where, "snapshot", "restore", str(folder), *refs(info), "--approve")
                self.assertEqual(restored["status"], "BOUND")
                self.assertEqual(cli(where, "report", "--run", run), first)
            second = cli(returned, "run", pending)
            self.assertEqual(first["events"][-1]["detail"]["artifact"], second["events"][-1]["detail"]["artifact"])
            self.assertEqual(hashes(stable), baseline)
            self.assertEqual(hashes(original/current["folder"]), source)
            print("COPY_ZIP", json.dumps(dict(crashes=crashes, retry=retry["status"], restored=2,
                                            physical_usb="NOT_RUN", power_loss="NOT_RUN")), flush=True)

"""Verify current and previous v2 runs through fresh, network-blocked CLI processes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER


class WireArchive(unittest.TestCase):
    def test_wire_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for version,sha in [("old","76f94a63d410083d776835173d103efd3f9f5d916e6b352b9765252eaf2e972e"),
                                ("new","ff96891652c0db350f2a438f2a1234b0ca067295fb372023b9a601758dd942b5")]:
                ref = "37935a3" if version=="old" else "3fd86dc"
                archive = Path(__file__).resolve().parents[1]/"packaging"/f"AXI-{ref}.zip"
                self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),sha)
                with zipfile.ZipFile(archive) as z:
                    self.assertIsNone(z.testzip())
                    for name, checksum in json.loads(z.read("manifest.json")).items():
                        self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),checksum)
                    z.extractall(root/version)
            launches = []
            def cli(*args, version="new", code=0):
                harness = DRIVER.replace("axi.pyz",version+"/axi.pyz")
                proc = subprocess.run([sys.executable,"-I","-X","utf8","-c",harness,*args],
                                      cwd=root,capture_output=True,timeout=30)
                launches.append(args[0])
                self.assertEqual(proc.returncode,code,proc.stderr[-320:])
                if code==2:
                    self.assertEqual(proc.stdout,b"")
                    return
                return json.loads(proc.stdout)
            vectors = json.loads(Path(__file__).with_name("envelope_vectors.json").read_bytes())
            for lang, vector in vectors.items():
                file = root/("한글 이름.axnode" if lang=="ko" else "latin.axnode")
                raw = bytes.fromhex(vector["hex"])
                if lang=="ko":
                    sample = Path(__file__).resolve().parents[1]/"docs/offline/examples/hangul.axnode"
                    self.assertEqual(sample.read_bytes(),raw)
                file.write_bytes(raw)
                for version in ("old","new"):
                    code = 2 if version=="old" and lang=="ko" else 0
                    index = cli("node","inspect",str(file),version=version,code=code)
                    check = cli("node","validate",str(file),version=version,code=code)
                    if not code:
                        self.assertEqual(index,dict(entries=vector["entries"],payloads_verified=False))
                        self.assertEqual(check,dict(envelope_sha256=vector["sha"],trust="UNASSESSED"))
                if lang=="ko":
                    held = cli("node","preflight",str(file),code=3)
                    self.assertEqual((held["status"],held["execution"]),("HOLD","NOT_RUN"))
                    cli("node","run",str(file),"0"*32,code=2)
                self.assertEqual(file.read_bytes(),bytes.fromhex(vector["hex"]))
            self.assertFalse((root/".axi").exists())
            damaged = bytearray(file.read_bytes())
            damaged[64] ^= 1
            file.write_bytes(damaged)
            self.assertFalse(cli("node","inspect",str(file))["payloads_verified"])
            cli("node","validate",str(file),code=2)
            damaged[-1] ^= 1
            file.write_bytes(damaged)
            cli("node","inspect",str(file),code=2)
            self.assertFalse((root/".axi").exists())
            print("WIRE_ZIP",json.dumps(dict(processes=len(launches), old=["en"],
                  new=["en","ko"], execution=held["execution"], trust="UNASSESSED")),flush=True)

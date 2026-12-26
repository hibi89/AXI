"""Only the pinned AXI ZIP and trusted CPython are needed on the preparation host."""
from pathlib import Path
import hashlib
import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
import zipfile
from test_generation_slot import ROOT


class PortableArchive(unittest.TestCase):
    def test_archive_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            bundle=folder/"AXI.zip"
            subprocess.run([sys.executable,"-I","-B",ROOT/"packaging/build.py",bundle],check=True,timeout=20)
            with zipfile.ZipFile(bundle) as z:
                target=Path(z.extract("portable.py",folder))
                names=z.namelist()
            build=runpy.run_path(str(target))["private_bundle"]
            sha=hashlib.sha256(bundle.read_bytes()).hexdigest()
            self.assertEqual(build(bundle,sha),bundle.read_bytes())
            for pin in (None,"",sha.upper(),"0"*64):
                with self.assertRaises(ValueError):
                    build(bundle,pin)
            for item in ("extra","missing","changed","collision"):
                altered=folder/(item+".zip")
                with zipfile.ZipFile(bundle) as z,zipfile.ZipFile(altered,"w") as out:
                    for name in names:
                        if name=="AXI-Pocket.html" and item=="missing":
                            continue
                        out.writestr(name,b"other" if name=="axi.pyz" and item=="changed" else z.read(name))
                    if item=="extra":
                        out.writestr("unknown.md",b"not an application file")
                    if item=="collision":
                        out.writestr("AXI.PYZ",b"different")
                with self.assertRaises(ValueError):
                    build(altered,hashlib.sha256(altered.read_bytes()).hexdigest())
            with target.open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaises(ValueError):
                build(bundle,sha)
            print("PORT_OK source")

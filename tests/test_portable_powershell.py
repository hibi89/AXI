"""Pre-launch comparison with Windows PowerShell on a separate trusted path."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1]/"packaging"/"verify-portable.ps1"


def shell():
    return [str(Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"),
            "-NoLogo","-NoProfile","-NonInteractive"]


def compare(test, folder, digest, code=0):
    env = {k:v for k,v in os.environ.items() if k.upper() not in ("PATH","PYTHONPATH","PYTHONHOME")}
    env["PATH"] = str(Path(os.environ["SystemRoot"])/"System32")
    run = subprocess.run(shell()+["-File",str(SCRIPT),"-Folder",str(folder),"-Inventory",digest],
                         cwd=SCRIPT.parent,env=env,capture_output=True,timeout=60)
    test.assertEqual(run.returncode,code,(run.stdout[-320:],run.stderr[-600:]))
    result = json.loads(run.stdout)
    test.assertEqual(result["status"],"VERIFIED" if code == 0 else "HOLD")
    return result


@unittest.skipUnless(sys.platform=="win32","Windows PowerShell")
class BeforeLaunch(unittest.TestCase):
    def test_power_before_python(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/"검사 폴더"
            root.mkdir()
            file = root/"AXI.cmd"
            file.write_bytes(b"@echo off\r\nexit /b 91\r\n")
            data = file.read_bytes()
            sha = lambda x: hashlib.sha256(x).hexdigest()
            manifest = root/"inventory.json"
            raw = json.dumps({"files":{"AXI.cmd":sha(data)}}).encode()
            manifest.write_bytes(raw)
            expected = sha(raw)
            self.assertEqual(compare(self,root,expected)["files"],1)
            compare(self,root,"0"*64,3)
            manifest.write_bytes(raw+b" ")
            compare(self,root,expected,3)
            empty = b'{"files":{}}'
            manifest.write_bytes(empty)
            file.unlink()
            compare(self,root,sha(empty),3)
            manifest.write_bytes(raw)
            compare(self,root,expected,3)
            file.write_bytes(data+b"!")
            compare(self,root,expected,3)
            file.write_bytes(data)
            extra = root/"extra"
            extra.write_bytes(b"x")
            compare(self,root,expected,3)
            extra.unlink()
            private = root/".axi"
            private.mkdir()
            (private/"note").write_bytes(b"outside inventory")
            compare(self,root,expected)
            target = Path(tmp)/"empty"
            target.mkdir()
            for link, dest in ((Path(tmp)/"alias", root),(root/"junction",target)):
                env = dict(os.environ,AXILINK=str(link),AXIDEST=str(dest))
                subprocess.run(shell()+["-Command","New-Item -ItemType Junction -Path $env:AXILINK -Target $env:AXIDEST -ErrorAction Stop | Out-Null"],
                               env=env,check=True,capture_output=True,timeout=20)
                self.assertTrue(link.is_dir())
                compare(self,link if dest==root else root,expected,3)
            self.assertEqual(file.read_bytes(),data)
            self.assertEqual(manifest.read_bytes(),raw)
            print("BEFORE_LAUNCH",json.dumps(dict(holds=8, junctions=2,kept=True)),flush=True)

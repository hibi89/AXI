"""The new offline page must be present and verified by Windows PowerShell."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from test_generation_slot import ROOT, unpack


def verify(case, archive=None):
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)/"공백 test"
        root.mkdir()
        if archive:
            unpack(case,root,*archive)
        else:
            out=root/"bundle.zip"
            subprocess.check_call([sys.executable,"-I",ROOT/"packaging/build.py",out])
            with zipfile.ZipFile(out) as z:
                z.extractall(root)
        manifest=root/"manifest.json"
        index=json.loads(manifest.read_bytes())
        path=root/"AXI-Pocket.html"
        raw=path.read_bytes()
        def invoke(action="Verify",error=None):
            result=subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-File","operate.ps1",
                                   action,"-HomeDir",root/"state"],cwd=root,capture_output=True,timeout=30)
            if error:
                case.assertNotEqual(result.returncode,0)
                case.assertIn(error,result.stderr)
                case.assertFalse((root/"state").exists())
            else:
                case.assertEqual(result.returncode,0,result.stderr[:700])
            return result.stdout
        case.assertIn(b"Verified",invoke())
        path.write_bytes(raw+b"x")
        invoke("Install",b"Checksum mismatch")
        path.write_bytes(raw)
        for change,error in (
            ({k:v for k,v in index.items() if k!=path.name},b"Required member missing"),
            ({**index,"other.html":index[path.name]},b"Unexpected member"),
            ({**index,path.name:[]},b"Invalid checksum"),
        ):
            manifest.write_text(json.dumps(change),encoding="ascii")
            invoke("Install",error)
        manifest.write_text(json.dumps(index),encoding="ascii")
        invoke("Install")
        case.assertIn(b"offline",invoke("Doctor"))
        invoke("Uninstall")
        case.assertEqual(path.read_bytes(),raw)
        print("INSTALL_OK",bool(archive))


@unittest.skipUnless(sys.platform=="win32","Windows PowerShell")
class InstallPocket(unittest.TestCase):
    def test_install_with_pocket(self):
        verify(self)

    def test_install_actual_zip(self):
        verify(self,("AXI-4872bbd.zip","865a3c17bb074e51cb4528315601aa58d8e6e13edd78c22aa86ec706e7068842"))

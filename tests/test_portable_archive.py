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

    @unittest.skipUnless(sys.platform=="win32","Windows private runtime")
    def test_portable_actual_zip(self):
        from test_portable_folder import PROBE
        from test_portable_powershell import shell
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            prepare=base/"준비"
            prepare.mkdir()
            bundle=ROOT/"packaging/AXI-6ada893.zip"
            self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),"3a57824da83ff460f7bfb22007ce036308b20fa45a8d005dbdef9d5e1eb3296e")
            with zipfile.ZipFile(bundle) as z:
                z.extractall(prepare)
            self.assertFalse((prepare/"build.py").exists())
            src,dst=base/"AXI 준비",base/"이동 결과"
            def call(cmd,cwd=prepare,env=None,code=0):
                r=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,timeout=110)
                self.assertEqual(r.returncode,code,(r.stdout[-400:],r.stderr[-600:]))
                return json.loads(r.stdout)
            builder=[sys.executable,"-I","-B","portable.py",str(src)]
            for extra in ([],["--archive",str(bundle),"--sha256","0"*64]):
                self.assertEqual(call(builder+extra,code=3)["status"],"HOLD")
                self.assertFalse(src.exists())
            args=builder+["--archive",str(bundle),"--sha256","3a57824da83ff460f7bfb22007ce036308b20fa45a8d005dbdef9d5e1eb3296e"]
            receipt=call(args)
            self.assertEqual(receipt["bundle"],"3a57824da83ff460f7bfb22007ce036308b20fa45a8d005dbdef9d5e1eb3296e")
            self.assertEqual(call(args,code=3)["status"],"HOLD")
            src.rename(dst)
            env={k:v for k,v in os.environ.items() if k.upper() in
                 {"SYSTEMROOT","WINDIR","SYSTEMDRIVE","TMP","TEMP","COMSPEC","PATHEXT"}}
            env["PATH"]=str(Path(os.environ["SYSTEMROOT"])/"System32")
            verify=shell()+["-File",str(prepare/"verify-portable.ps1"),"-Folder",
                            str(dst),"-Inventory",receipt["inventory"]]
            self.assertEqual(call(verify,env=env)["status"],"VERIFIED")
            self.assertEqual(call([os.environ["COMSPEC"],"/d","/c","Check.cmd"],cwd=dst,env=env)["status"],"BASIC_ONLY")
            env.update(TCL_LIBRARY=str(dst/"runtime/tcl/tcl8.6"),TK_LIBRARY=str(dst/"runtime/tcl/tk8.6"))
            observed=call([str(dst/"runtime/python.exe"),"-I","-B","-X","utf8","-c",PROBE],cwd=dst,env=env)
            self.assertEqual(observed["result"]["status"],"BASIC_ONLY")
            page=dst/"app/AXI-Pocket.html"
            page.write_bytes(page.read_bytes()+b"\n")
            self.assertEqual(call(verify,env=env,code=3)["status"],"HOLD")
            print("PORT_OK",receipt["files"],observed["checked_modules"])

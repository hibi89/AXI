"""Export only the fixed public zipapp after checksum validation on both hosts."""
import base64
import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
from axz_p64 import emit
from build_axi_kit import build
from axz_p84 import block

EXPECTED = "353a8de9742cab35ce5387d0b2e3a3e9b14378602c34e66613e7b0ecb688ebe4"


def run():
    archive = build()
    assert hashlib.sha256(archive).hexdigest()==EXPECTED
    obj = subprocess.run(["git","hash-object","--stdin"],input=archive,capture_output=True,check=True)
    oid = obj.stdout.decode().strip()
    with TemporaryDirectory() as tmp:
        kit = Path(tmp)/"axi-review.pyz"
        kit.write_bytes(archive)
        # Deny sockets only in a forked test process on Linux, prior to interpreter exec.
        args = {"preexec_fn":block} if sys.platform=="linux" else {}
        for i in range(3):
            p = subprocess.run([sys.executable,"-I","-B",str(kit),"--demo"],
                               capture_output=True,cwd=tmp,timeout=25,**args)
            assert p.returncode==0 and b'"window":3' in p.stdout
            if i:
                assert p.stdout==previous
            previous = p.stdout
        assert kit.read_bytes()==archive
        emit(method="kit_build",tested=3,missed=0,sha256=EXPECTED,blob=oid,
             socket_deny="applied" if args else "NOT_RUN")
    if sys.platform=="linux":
        data = base64.b64encode(archive).decode()
        for i in range(0,len(data),1600):
            print("AXI_PUBLIC_KIT",i,data[i:i+1600])

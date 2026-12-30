"""Verify CRLF/LF checkout variation and the standalone JSON example."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from axz_p15 import fixed
from axz_p13 import TARGET


def run():
    folder = Path(__file__).resolve().parent
    sample = (folder/"axi_review_example.json").read_bytes()
    assert json.loads(sample)["spec"]==fixed()
    raw = (folder/"axi_review.py").read_bytes()
    lf = raw.replace(b"\r\n",b"\n")
    crlf = lf.replace(b"\n",b"\r\n")
    assert raw in (lf,crlf) and b"\r" not in lf
    checks = []
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"axi_review.py"
        for code in (lf,crlf):
            path.write_bytes(code)
            for data in (sample.replace(b"\r\n",b"\n"),sample.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")):
                proc = subprocess.run([sys.executable,"-I","-B",str(path)],input=data,
                                     capture_output=True,cwd=tmp,timeout=10,check=True)
                result = json.loads(proc.stdout)
                assert result["status"]=="REVIEW" and not result["effects"] and result["candidate"]==TARGET
                checks.append(result["evidence"])
    assert len(set(checks))==1
    print("LAB_RESULT "+json.dumps(dict(method="newlines",tested=len(checks),missed=0,
          checkout=len(raw),breaks=lf.count(b"\n"),crlf=raw.count(b"\r\n"),
          canonical=sha256(lf).hexdigest(),original=sha256(raw).hexdigest(),
          evidence=checks[0]),sort_keys=True))

"""Measure CLI echo and verbose token IDs only on fixed nonsecret UTF-8 probes."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from axz_p89 import launch,guard,EXE
from axz_p64 import emit,digest
import subprocess
import re
from axi_prompt import prompt_args


def probe(msg,mode):
    path = Path("probe.txt")
    if mode=="file":
        path.write_bytes(msg.encode())
    cmd = ["./"+EXE,"-m","model.gguf","-ngl","0","-t","4","-c","1024","-n","1",
           "--temp","0","--seed","42","--no-conversation","--verbose-prompt"]
    with prompt_args(msg,Path.cwd()) as args:
        p = subprocess.run(cmd+args,stdin=subprocess.DEVNULL,capture_output=True,timeout=30)
        assert p.returncode==0,p.stderr[-250:]
    assert not (Path.cwd()/args[-1]).exists()
    error = p.stderr.decode(errors="replace").replace("\r\n","\n")
    out = p.stdout.decode(errors="replace").replace("\r\n","\n")
    tokens = re.findall(r"(?m)^\s*(-?\d+)\s+->",error)
    return [digest(msg),msg in out,msg in error,len(tokens),digest(tokens) if tokens else None,
            out.count("\ufffd"),error.count("\ufffd")]


def run():
    launch(__file__)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    guard()
    for mode in ("framed",):
        for label,value in (("en","2+3=? Reply only with the number."),("ko","2와 3을 더한 결과를 숫자만 적어 줘."),("path",r"합성 C:\new\temp\trial"),("unicode","가나다 Ω 東京")):
            rows = [probe(value+"\n"*n,mode) for n in range(3)]
            emit(method=label+"_"+mode,tested=3,missed=sum(not x[1] for x in rows),
                 columns="input_sha,echo_matches,diagnostic_matches,tokens,token_sha,replacement_out,replacement_err",
                 rows=rows)

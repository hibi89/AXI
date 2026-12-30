"""Control for Unicode CLI arguments using the same UTF-8 bytes in a private temporary file."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from axz_p89 import launch,guard,EXE
from axz_p64 import emit,digest
from time import monotonic
import subprocess
import hashlib


def paired(prompt,mode):
    raw = prompt.encode("utf-8")
    path = Path("query.txt")
    if mode=="file":
        path.write_bytes(raw)
    cmd = ["./"+EXE,"-m","model.gguf","-ngl","0","-t","4","-c","1024","-n","16",
           "--temp","0","--seed","42","--no-conversation","--no-display-prompt"]
    cmd.extend(["-f",str(path)] if mode=="file" else ["-p",prompt])
    start = monotonic()
    p = subprocess.run(cmd,stdin=subprocess.DEVNULL,capture_output=True,timeout=40)
    assert p.returncode==0
    text = p.stdout.decode().strip().removesuffix("[end of text]").strip()
    return [digest(text),len(text),round((monotonic()-start)*1000,2),hashlib.sha256(raw).hexdigest(),text]


def run():
    launch(__file__,480)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    guard()
    for language in ("english","korean"):
        for mode in ("argv","file"):
            rows = []
            for i,(a,b) in enumerate(((2,3),(1,6),(4,5),(3,1),(6,2),(2,3))):
                msg = (f"{a}+{b}=? Reply only with the number." if language=="english"
                       else f"{a}와 {b}을 더한 결과를 숫자만 적어 줘.")
                prompt = ("<|im_start|>user\n"+msg+" /no_think<|im_end|>\n"
                          "<|im_start|>assistant\n<think>\n\n</think>\n\n")
                row = paired(prompt,mode)
                ok = row.pop()==str(a+b)
                rows.append([ok,*row])
            emit(method=language+"_"+mode,tested=6,missed=sum(not x[0] for x in rows),
                 rows=rows,repeat=rows[0][1]==rows[-1][1])

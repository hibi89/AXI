"""Paired Windows/Linux file transport and AXNODE replay. Only the CLI gets the prompt."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
import json
import subprocess
from time import monotonic
from axz_p89 import launch,guard,EXE,WIN
from axz_p86 import learn,replay,N,assess,contract,LIMITS
from axz_p78 import cases,BOUNDS,prompt
from axz_p76 import convert
from axz_p64 import emit,bench,digest
from axi_prompt import prompt_args


def infer(t):
    names = ", ".join(t["inputs"])
    skeleton = "def solve("+names+"):\n    # "+t["request"]+"\n    return"
    text = "Implement this Python 3 function in a single return statement. "+LIMITS+"\n"+skeleton+" "
    message = ("<|im_start|>user\n"+text+" /no_think<|im_end|>\n"
               "<|im_start|>assistant\n<think>\n\n</think>\n\n"
               +"```python\n"+skeleton)
    cmd = ["./"+EXE,"-m","model.gguf","-ngl","0","-t","4","-c","1024","-n","96",
           "--temp","0","--seed","42","--no-conversation","--no-display-prompt"]
    start = monotonic()
    with prompt_args(message,Path.cwd()) as args:
        p = subprocess.run(cmd+args,stdin=subprocess.DEVNULL,capture_output=True,timeout=60)
    assert not Path(args[-1]).exists(),"prompt still present"
    if p.returncode:
        raise RuntimeError((p.returncode,p.stderr[-350:].decode(errors="replace")))
    ms = round((monotonic()-start)*1000,2)
    lines = p.stdout.decode().strip().removesuffix("[end of text]").strip().splitlines()
    try:
        expression = convert(lines[0].strip()) if lines else None
    except bench.ERRORS:
        expression = None
    return expression,ms,digest(message)


def worker():
    guard()
    accepted = []
    for style in ("canonical","korean"):
        rows = []
        for bounds in BOUNDS:
            t = contract(N,bounds) if style=="canonical" else prompt("count",N,bounds,style)
            expr,ms,request_id = infer(t)
            checks,_ = cases("count",N,bounds)
            n,errors,h = assess(expr,N,bounds)
            gate = bool(expr and not bench.score(bench.Program(expr),checks)[1])
            rows.append([bounds,h,n,errors,gate,ms,request_id])
            if gate and not errors and style=="canonical":
                accepted.append([*learn(t,expr,checks),bounds])
        emit(method=style,tested=len(rows),missed=sum(bool(x[3]) for x in rows),rows=rows,
             columns="bounds,expression_sha256,total,wrong,gate,ms,prompt_sha256")
    assert accepted
    Path("model.gguf").unlink()
    Path(EXE).unlink()
    child = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"again"],
                    input=json.dumps(accepted).encode(),capture_output=True,timeout=120)
    assert child.returncode==0,child.stderr[-650:]
    print(child.stdout.decode().strip())


def run():
    launch(__file__,650)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    worker()
if __name__=="__main__" and sys.argv[1:]==["again"]:
    assert not Path(EXE).exists() and not Path("model.gguf").exists()
    records = json.load(sys.stdin)
    for row in records:
        replay(row)
    emit(method="restart",tested=6*len(records),missed=0,models=0,packages=len(records))

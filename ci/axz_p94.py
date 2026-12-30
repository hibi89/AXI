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


def infer(t,threads):
    names = ", ".join(t["inputs"])
    skeleton = "def solve("+names+"):\n    # "+t["request"]+"\n    return"
    text = "Implement this Python 3 function in a single return statement. "+LIMITS+"\n"+skeleton+" "
    message = ("<|im_start|>user\n"+text+" /no_think<|im_end|>\n"
               "<|im_start|>assistant\n<think>\n\n</think>\n\n"
               +"```python\n"+skeleton)
    cmd = ["./"+EXE,"-m","model.gguf","-ngl","0","-t",str(threads),"-tb",str(threads),"-c","1024","-n","96",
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
    for turn in range(3):
        results = {}
        for i,bounds in enumerate(BOUNDS):
            for style in ("korean","canonical"):
                t = prompt("count",N,bounds,style) if style=="korean" else contract(N,bounds)
                checks,_ = cases("count",N,bounds)
                for threads in (1,4)[::(-1)**(turn+i)]:
                    try:
                        expr,ms,msg = infer(t,threads)
                        n,errors,h = assess(expr,N,bounds)
                        gate = bool(expr and not bench.score(bench.Program(expr),checks)[1])
                        issue = None
                    except (RuntimeError,OSError,subprocess.TimeoutExpired,UnicodeError) as ex:
                        expr,h,ms,msg,errors,gate = None,None,None,None,397,False
                        issue = [type(ex).__name__,ex.args[0][0] if type(ex) is RuntimeError else None]
                    results.setdefault((style,threads),[]).append([bounds,h,errors,gate,ms,msg,issue])
        for (style,threads),r in results.items():
            emit(method=f"{style}_{threads}_{turn}",tested=4,missed=sum(bool(x[2]) for x in r),
                 rows=r,errors=sum(x[6] is not None for x in r),
                 columns="bounds,expression_sha256,wrong,gate,ms,prompt_sha256,error")


def run():
    launch(__file__,900)


if __name__=="__main__" and sys.argv[1:]==["child"]:
    worker()

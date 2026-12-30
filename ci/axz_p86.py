"""CLI -> checked expression -> temporary AXNODE -> fresh offline Python without model."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from argparse import Namespace
from time import monotonic
import json
import subprocess
from axi import registry,node,storage
from axi.__main__ import solve
from axi.task import digest
from axz_p64 import emit,bench
from axz_p66 import spec
from axz_p75 import LIMITS
from axz_p76 import convert
from axz_p77 import contract,assess,sample,NAMES,reference
from axz_p78 import cases
from axz_p85 import offline,cli,block

N = NAMES[0]


def cold(t):
    names = ", ".join(t["inputs"])
    skeleton = "def solve("+names+"):\n    # "+t["request"]+"\n    return"
    text = "Implement this Python 3 function in a single return statement. "+LIMITS+"\n"+skeleton+" "
    prompt = ("<|im_start|>user\n"+text+" /no_think<|im_end|>\n"
              "<|im_start|>assistant\n<think>\n\n</think>\n\n"
              +"```python\n"+skeleton)
    raw,ms = cli(prompt)
    line = raw.removesuffix("[end of text]").strip().splitlines()[0].strip()
    try:
        return convert(line),ms
    except bench.ERRORS:
        return None,ms


def learn(t,expr,checks):
    source = spec(t,sample(N,[1,-2,-1,0]))
    rid = storage.submit(source)
    storage.execute(rid,lambda x:solve(x,supplied=dict(expression=expr)))
    draft = registry.extract(rid)
    name,ver = draft["node"],draft["version"]
    assert registry.verify(name,ver,checks)["state"]=="validated"
    registry.change(name,ver,"promote","sandbox only")
    return name,ver,node.write_package(name,ver)["file"]


def replay(record):
    assert not Path("model.gguf").exists() and not Path("llama-cli").exists()
    name,ver,path,bounds = record
    path = Path(path)
    t = contract(N,bounds)
    for i in range(4):
        x = sample(N,[-6,-5,-2,0,0,1],t=17+i,w=5)
        rid = storage.submit(spec(t,x))
        receipt = node.operate(Namespace(file=path,op="run",run_id=rid))
        event = receipt["events"][-2]["detail"]
        assert event["route"]=="AXNODE" and event["model_calls"]==0
        val = json.loads(Path(".axi/objects",receipt["events"][-1]["detail"]["artifact"]).read_bytes())
        assert val=={"value":reference(x,N,bounds)}
    def denied(t):
        rid = storage.submit(spec(t,x))
        try:
            node.operate(Namespace(file=path,op="run",run_id=rid))
        except PermissionError:
            return
        raise AssertionError("unapproved package")
    denied(contract(N,(not bounds[0],bounds[1])))
    registry.change(name,ver,"revoke","sandbox end")
    denied(t)


def worker():
    block()
    records = []
    for a in (False,True):
        for b in (True,False):
            bounds = (a,b)
            t = contract(N,bounds)
            expr,ms = cold(t)
            checks,_ = cases("count",N,bounds)
            total,errors,h = assess(expr,N,bounds)
            valid = bool(expr and not bench.score(bench.Program(expr),checks)[1] and not errors)
            emit(method="cli_"+str(int(a))+str(int(b)),tested=total,missed=errors,
                 expression=h,accepted=valid,cold_ms=ms)
            if valid:
                records.append([*learn(t,expr,checks),bounds])
    assert records
    if records:
        # Discard only this run's two temporary downloaded assets before replay.
        Path("model.gguf").unlink()
        Path("llama-cli").unlink()
        child = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"again"],
                          input=json.dumps(records).encode(),capture_output=True,timeout=90)
        assert child.returncode==0,child.stderr[-500:]
        print(child.stdout.decode().strip())


def run():
    offline(__file__,450)


if __name__=="__main__":
    if sys.argv[1:]==["child"]:
        worker()
    if sys.argv[1:]==["again"]:
        block()
        records = json.load(sys.stdin)
        start = monotonic()
        for row in records:
            replay(row)
        emit(method="restarted",tested=len(records)*6,missed=0,packages=len(records),
             model_calls=0,ms=round((monotonic()-start)*1000,2))

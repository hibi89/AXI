"""Real loopback provider for AXI's existing bounded-expression evaluator."""
import json
from pathlib import Path
import random
import sys
from collections import Counter
from axi import backend40 as bench
from axi.task import parse,digest
from axi.model import ModelError
from axz_p61 import runtime,request,WEIGHTS,BINARY
from axz_p62 import usage

MODEL = "Qwen3-0.6B-Q8_0"
SEED = 42
LIMIT = 96
ORDER = 6401


def dataset():
    root = Path(__file__).resolve().parents[1]
    suite = root/"benchmarks"/"backend40"
    tasks,a = bench.read_file(suite/"requests.json")
    oracle,b = bench.read_file(suite/"oracle.json")
    bench.validate_suite(tasks,oracle)
    return tasks,oracle,a,b


class Local:
    def __init__(self,name,limit):
        assert name==MODEL and limit==2
        self.history = []

    def complete(self,message):
        prompt = ("<|im_start|>user\n"+message+" /no_think<|im_end|>\n"
                  "<|im_start|>assistant\n<think>\n\n</think>\n\n")
        return request("/completion",dict(prompt=prompt,n_predict=LIMIT,temperature=0,
                       seed=SEED,cache_prompt=False,stop=["<|im_end|>"]))

    def generate(self,message):
        assert len(self.history)<2
        row = dict(prompt=None,output=None,cut=False)
        self.history.append(row)
        try:
            response = self.complete(message)
            timing = response["timings"]
            row.update(prompt=timing["prompt_n"],output=timing["predicted_n"],
                       cut=timing["predicted_n"]==LIMIT)
            if response.get("truncated"):
                raise ModelError("truncated")
            return parse(response["content"].strip())
        except (OSError,RuntimeError,KeyError,ValueError) as exc:
            raise ModelError(type(exc).__name__) from exc


def emit(**row):
    print("LAB_RESULT "+json.dumps(row,sort_keys=True),flush=True)


def report(method,rows):
    counts = Counter(x["status"] for x in rows)
    hist = [u for x in rows for u in x["usage"] or []]
    emit(method=method,tested=len(rows),missed=len(rows)-counts["PASS"],
         status=counts,by_split={s:[sum(x["status"]=="PASS" for x in rows if x["split"]==s),
                        sum(x["split"]==s for x in rows)] for s in bench.SPLITS},
         probes=[sum(x["passed"] for x in rows),sum(x["probes"] for x in rows)],
         routes=Counter(x["route"] for x in rows),calls=len(hist),
         incomplete=sum(h["prompt"] is None for h in hist),cut=sum(h["cut"] for h in hist),
         prompt=sum(h["prompt"] or 0 for h in hist),output=sum(h["output"] or 0 for h in hist),
         wall_ms=round(sum(x["wall_ns"] for x in rows)/1e6,2),
         failure=Counter(("semantic" if x["candidate_hash"] else "invalid") for x in rows if x["status"]!="PASS"))
    for i in range(0,len(rows),10):
        chunk = rows[i:i+10]
        emit(method=method+"_details",tested=len(chunk),missed=sum(x["status"]!="PASS" for x in chunk),
             columns="id,status,passed,total,calls,ms,candidate_sha256,first_error",
             rows=[[x["id"],x["status"],x["passed"],x["probes"],len(x["usage"] or []),
                    round(x["wall_ns"]/1e6,2),x["candidate_hash"],x["errors"][:1]] for x in chunk])


def run():
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    tasks,oracle,a,b = dataset()
    arms = ["B0","B1"]
    rows = {arm:[] for arm in arms}
    random.Random(ORDER).shuffle(tasks)
    with runtime() as (child,ms):
        emit(method="manifest",tested=0,missed=0,requests=a,oracle=b,weights=WEIGHTS[2],
             binary=BINARY[2],order=ORDER,seed=SEED,limit=LIMIT,context=1024,start_ms=ms)
        for i,t in enumerate(tasks):
            for arm in arms[::(-1)**i]:
                rows[arm].append(bench.measure(t,oracle[t["id"]],"model",{},MODEL,arm,Local))
        for arm in arms:
            report(arm,rows[arm])
        emit(method="server",tested=0,missed=0,peak_kib=usage(child.pid))

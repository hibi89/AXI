"""Separate proposal, additional checks and scoring. No promotion."""
from collections import Counter
from time import monotonic
import json
import random
import sys
from axi import backend40 as bench
from axi.task import digest,canonical
from axz_p64 import dataset,Local,emit,MODEL,SEED,LIMIT,WEIGHTS,BINARY,runtime,request
from axz_p65 import Bare
from axz_p66 import disjoint

ORDER = 6701
MODES = ["bare","compact","demo","typed"]
FORMAT = """Write one Python expression using only the input variables. No assignment or Markdown.
Use None for null. Use list comprehensions instead of generators. No imports or attributes.
Functions include len, sum, min, max, sorted, lower(s), strip(s), merge(a,b), get(d,key,default).
"""
DEMOS = """Inputs: width, height
Task: The area of a rectangle if both dimensions exceed zero, otherwise null.
Expression: width * height if width > 0 and height > 0 else None
Inputs: names
Task: Return lengths of all nonempty names.
Expression: [len(x) for x in names if x]
"""


def propose(t,mode,example):
    m = Bare(MODEL,2)
    if mode!="bare":
        m = Local(MODEL,2)
        def complete(message):
            text = FORMAT+(DEMOS if mode in ("demo","typed") else "")
            text += "Inputs: "+", ".join(t["inputs"])+"\nTask: "+t["request"]
            if mode=="typed":
                text += "\nExample: "+canonical(example[0])+" -> "+canonical(example[1])
            text += "\nExpression:"
            prompt = ("<|im_start|>user\n"+text+" /no_think<|im_end|>\n"
                      "<|im_start|>assistant\n<think>\n\n</think>\n\n")
            r = request("/completion",dict(prompt=prompt,n_predict=LIMIT,temperature=0,
                        seed=SEED,cache_prompt=False,stop=["<|im_end|>","\n"]))
            r["content"] = json.dumps({"expression":r["content"].strip()})
            return r
        m.complete = complete
    start = monotonic()
    try:
        _,expr = bench.solve(t,m,0)
    except bench.ERRORS:
        expr = None
    return expr,m.history,round((monotonic()-start)*1000,2)


def vet(expr,checks):
    if not expr:
        return "invalid"
    n,errors = bench.score(bench.Program(expr),checks)
    return "rejected" if errors else "candidate"


def run():
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    tasks,oracle,a,b = dataset()
    checks = disjoint(tasks,oracle)
    chosen = [t for t in tasks if t["id"] in checks]
    random.Random(ORDER).shuffle(chosen)
    with runtime() as (child,ms):
        emit(method="manifest",tested=0,missed=0,requests=a,oracle=b,weights=WEIGHTS[2],
             binary=BINARY[2],order=ORDER,seed=SEED,limit=LIMIT,context=1024,start_ms=ms)
        proposals = {m:{} for m in MODES}
        for i,t in enumerate(chosen):
            key = t["id"]
            k = i%len(MODES)
            for mode in MODES[k:]+MODES[:k]:
                expr,h,dt = propose(t,mode,checks[key][0])
                status = vet(expr,checks[key])
                proposals[mode][key] = [expr,status,h,dt]
        for m in MODES:
            rows = []
            for key,(expr,status,h,dt) in proposals[m].items():
                passed = vet(expr,oracle[key])=="candidate"
                rows.append([key,status,passed,digest(expr) if expr else None,h[0],dt])
            emit(method=m,tested=len(rows),missed=sum(not r[2] for r in rows),
                 filtered=Counter(r[1] for r in rows),
                 unsafe=sum(r[1]=="candidate" and not r[2] for r in rows),
                 retained=sum(r[1]=="candidate" and r[2] for r in rows),
                 columns="id,precheck,scored_pass,candidate_sha256,usage,ms",rows=rows)

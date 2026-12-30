"""First-solution experiments. Only receives a public problem and four visible examples."""
import ast
import json
import subprocess
from pathlib import Path
from time import monotonic
from axi.backend40 import ERRORS,Program,score
from axi.task import digest,canonical
from axi_model_gate import Session
from axi_prompt import prompt_args
from axz_p75 import LIMITS
from axz_p76 import convert
from axz_p89 import EXE


def cli(prompt):
    cmd = ["./"+EXE,"-m","model.gguf","-ngl","0","-t","4","-tb","4","-c","1024","-n","96",
           "--temp","0","--seed","42","--no-conversation","--no-display-prompt"]
    start = monotonic()
    with prompt_args(prompt,Path.cwd()) as args:
        p = subprocess.run(cmd+args,stdin=subprocess.DEVNULL,capture_output=True,timeout=60)
    if p.returncode:
        raise RuntimeError((p.returncode,"cli"))
    lines = p.stdout.decode("utf-8").strip().removesuffix("[end of text]").strip().splitlines()
    try:
        expression = convert(lines[0].strip()) if lines else None
    except ERRORS:
        expression = None
    return expression,round((monotonic()-start)*1000,2),digest(prompt)


def fitness(source,pairs):
    if not source:
        return 0
    try:
        return score(Program(source),pairs)[0]
    except ERRORS:
        return 0


def locate(packet):
    # Try cheap, neutral interventions to identify a small suspect span.
    src = packet["source"]
    tree = ast.parse(src,mode="eval")
    original = fitness(src,packet["examples"])
    ranks = []
    spans = {(n.col_offset,n.end_col_offset) for n in ast.walk(tree)
             if isinstance(n,ast.expr) and isinstance(getattr(n,"ctx",ast.Load()),ast.Load)}
    assert src.isascii() and "\n" not in src
    for i,j in sorted(spans):
        if src[i:j]==src:
            continue
        best = max(fitness(src[:i]+"("+v+")"+src[j:],packet["examples"])
                   for v in ["0","1","-1","None"]+packet["inputs"])
        if best>original:
            ranks.append((-best,j-i,i,j))
    if ranks:
        _,_,i,j = min(ranks)
        return i,j
    return 0,len(src)


def message(packet,mode):
    src = packet["source"]
    left,right = (0,len(src))
    text = "Fix this pure Python function. "+LIMITS+"\n"
    text += packet["request"]+"\nCurrent incorrect return: "+src+"\n"
    for x,y in packet["examples"]:
        text += canonical(x)+" -> "+canonical(y)+"\n"
    if mode=="span":
        left,right = locate(packet)
    if (left,right)!=(0,len(src)):
        text += "Replace ONLY the HOLE with a Python expression: "+src[:left]+"(HOLE)"+src[right:]
        prefix = "replacement ="
    else:
        text += "Return the corrected result in one Python expression on one line."
        prefix = "def solve("+", ".join(packet["inputs"])+"):\n    return"
    full = ("<|im_start|>user\n"+text+" /no_think<|im_end|>\n"
            "<|im_start|>assistant\n<think>\n\n</think>\n\n```python\n"+prefix)
    return full,(left,right)


def propose(packet,mode,session):
    start = monotonic()
    prompt,(i,j) = message(packet,mode)
    old = session.attempts
    output = session.propose(prompt)
    source = packet["source"]
    expr = output.expression
    partial = (i,j)!=(0,len(source))
    if expr and partial:
        try:
            expr = convert(source[:i]+"("+expr+")"+source[j:])
        except ERRORS:
            expr = None
    return expr,dict(calls=session.attempts-old,origin=output.state,reason=output.reason,
                     prompt=digest(prompt),partial=partial,ms=round((monotonic()-start)*1000,2))

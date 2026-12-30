"""Measure enclosing Markdown, not arbitrary substrings. No generated text in logs."""
import re
import random
import sys
from collections import Counter
from axz_p64 import Local,request,runtime,usage,SEED,MODEL,LIMIT,WEIGHTS,BINARY,bench,report,emit,dataset
from axz_p67 import FORMAT,DEMOS
from axi.task import parse
ORDER = 6801


class Wrapped(Local):
    stats = Counter()
    demo = False
    opened = False
    def complete(self,message):
        info = message.split("Inputs are variables: ",1)[1]
        text = FORMAT+(DEMOS if self.demo else "")+"Inputs: "+info+"\nExpression:"
        prompt = ("<|im_start|>user\n"+text+" /no_think<|im_end|>\n"
                  "<|im_start|>assistant\n<think>\n\n</think>\n\n")
        if self.opened:
            prompt += "```python\n"
        r = request("/completion",dict(prompt=prompt,n_predict=LIMIT,temperature=0,
                    seed=SEED,cache_prompt=False,stop=["<|im_end|>"]))
        value = (("```python\n" if self.opened else "")+r["content"]).strip()
        matched = re.fullmatch(r"```(?:python|py)?[ \t]*\r?\n(.*?)\r?\n```",value,re.S)
        if matched:
            value = matched.group(1).strip()
            kind = "fenced"
        elif "```" in value:
            kind = "partial"
            value = ""
        else:
            kind = "plain"
        self.stats[(type(self).__name__,kind)] += 1
        import json
        r["content"] = json.dumps({"expression":value})
        return r


class Guided(Wrapped):
    demo = True


class Opened(Guided):
    opened = True


def run():
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    tasks,oracle,a,b = dataset()
    methods = [Wrapped,Guided,Opened]
    rows = {m:[] for m in methods}
    random.Random(ORDER).shuffle(tasks)
    with runtime() as (child,ms):
        emit(method="manifest",tested=0,missed=0,requests=a,oracle=b,weights=WEIGHTS[2],
             binary=BINARY[2],order=ORDER,seed=SEED,limit=LIMIT,context=1024,start_ms=ms)
        for i,t in enumerate(tasks):
            k = i%len(methods)
            for m in methods[k:]+methods[:k]:
                rows[m].append(bench.measure(t,oracle[t["id"]],"model",{},MODEL,"B0",m))
        for m in methods:
            report(m.__name__,rows[m])
        emit(method="format",tested=0,missed=0,types={":".join(k):v for k,v in Wrapped.stats.items()})
        emit(method="server",tested=0,missed=0,peak_kib=usage(child.pid))

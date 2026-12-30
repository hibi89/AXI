"""Format-only ablation. Same task, same allowed language and no examples from the suite."""
import random
import sys
from axz_p64 import (Local,request,runtime,usage,SEED,MODEL,LIMIT,WEIGHTS,BINARY,
                     bench,report,emit,dataset)

PREFIX = '{"expression":"'
ORDER = 6501


class Original(Local):
    def complete(self,message):
        response = super().complete(message)
        self.raw = response["content"]
        return response

    def generate(self,message):
        try:
            return super().generate(message)
        finally:
            Archive.raw = getattr(self,"raw",None)


class Archive(Local):
    raw = None
    def generate(self,message):
        from axi.task import parse
        import re
        if self.raw is None:
            raise ValueError("no response")
        text = self.raw.strip()
        match = re.fullmatch(r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n```",text,re.S)
        return parse(match.group(1) if match else text)


class Prefill(Local):
    def complete(self,message):
        prompt = ("<|im_start|>user\n"+message+" /no_think<|im_end|>\n"
                  "<|im_start|>assistant\n<think>\n\n</think>\n\n"+PREFIX)
        response = request("/completion",dict(prompt=prompt,n_predict=LIMIT,temperature=0,
                           seed=SEED,cache_prompt=False,stop=["<|im_end|>"]))
        response["content"] = PREFIX+response["content"]
        return response


class Bare(Local):
    def complete(self,message):
        import json
        wording = "Reply only with a JSON object with a single string field expression."
        assert wording in message
        text = message.replace(wording,"Output one line containing only a Python expression, no Markdown.")
        prompt = ("<|im_start|>user\n"+text+" /no_think<|im_end|>\n"
                  "<|im_start|>assistant\n<think>\n\n</think>\n\n")
        response = request("/completion",dict(prompt=prompt,n_predict=LIMIT,temperature=0,
                           seed=SEED,cache_prompt=False,stop=["<|im_end|>","\n"]))
        response["content"] = json.dumps(dict(expression=response["content"].strip()))
        return response


def run():
    if sys.platform!="linux":
        emit(method="windows_not_run",tested=0,missed=0)
        return
    tasks,oracle,a,b = dataset()
    methods = [Original,Prefill,Bare]
    rows = {m:[] for m in methods+[Archive]}
    random.Random(ORDER).shuffle(tasks)
    with runtime() as (child,ms):
        emit(method="manifest",tested=0,missed=0,requests=a,oracle=b,weights=WEIGHTS[2],
             binary=BINARY[2],order=ORDER,seed=SEED,limit=LIMIT,context=1024,start_ms=ms)
        for i,t in enumerate(tasks):
            k = i%len(methods)
            for m in methods[k:]+methods[:k]:
                rows[m].append(bench.measure(t,oracle[t["id"]],"model",{},MODEL,"B0",m))
            rows[Archive].append(bench.measure(t,oracle[t["id"]],"model",{},MODEL,"B0",Archive))
        for m in methods+[Archive]:
            report(m.__name__,rows[m])
        emit(method="server",tested=0,missed=0,peak_kib=usage(child.pid))

"""Qwen3-4B hosted CPU adapter, request and response record for exact offline replay."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from time import perf_counter
from axi.task import digest,parse
from speed_r008 import request


class Caller:
    def __init__(self, budget=4):
        self.calls=[]
        self.budget=budget

    def generate(self,message):
        index=len(self.calls)
        assert index<self.budget
        prompt="<|im_start|>user\n"+message+"<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
        start=perf_counter()
        raw=request("/completion",dict(prompt=prompt,n_predict=182,temperature=0,seed=42,
            cache_prompt=False,stop=["<|im_end|>"],json_schema={"type":"object"}))
        try:
            data=parse(raw["content"])
        except (ValueError,TypeError,RecursionError):
            data={}
        timing=raw["timings"]
        self.calls.append(dict(us=round((perf_counter()-start)*1e6),tokens=timing["predicted_n"],
                  input_tokens=timing.get("prompt_n"),prompt=digest(message),wrapped=digest(prompt),
                  output=digest(data),reply=data))
        return data

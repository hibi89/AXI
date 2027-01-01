"""Real symbolic proposals, no stock quantities, no reference import."""
import os,sys
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.task import canonical,digest
from axi.zero import answer,verify_answer
from axi.zero_counts import parse_count
from axi.zero_counts import solve_count
from axi.zero_lab import symbols,parse_program
from speed_r008 import runtime,emit
from speed_r032 import Caller
from zero_domains35 import TEMPLATES,rows
from speed_r008 import request,ms,monotonic
from axi.task import parse


class Direct:
    """One direct numerical prediction, only for the original example."""
    def generate(self,message):
        prompt="<|im_start|>user\n"+message+"<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
        t=monotonic()
        reply=request("/completion",dict(prompt=prompt,n_predict=44,temperature=0,seed=358,
            cache_prompt=False,stop=["<|im_end|>"],json_schema={"type":"object",
            "properties":{"value":{"type":"integer"}},"required":["value"],"additionalProperties":False}))
        self.call=dict(ms=ms(t),tokens=reply["timings"]["predicted_n"],key="value",
                       prompt=digest(prompt),output=digest(reply["content"]))
        return parse(reply["content"])


def predict(program,env):
    try:
        v=program.run(env) if program else None
        return v if type(v) is int else None
    except (ValueError,TypeError,ArithmeticError,KeyError,RecursionError):
        return None


def compute(name):
    template=TEMPLATES[name]
    initial,*tests=rows(name)
    question=template.format(*initial)
    plan,stock,_=parse_count(question)
    assert tuple(stock.values())==initial
    model=Caller()
    result=answer(question,challenge_model=model)
    assert verify_answer(question,result)
    lab=result["lab"]
    direct=Direct()
    one=answer(question,model=direct)
    direct_checks=one["audit"]["checks"]
    direct_guess=direct_checks[0]["proposed"] if direct_checks else None
    programs=[]
    for expression in lab["model_candidates"]:
        try:
            programs.append(parse_program(expression,symbols(plan)))
        except (ValueError,TypeError,RecursionError,SyntaxError,OverflowError):
            programs.append(None)
    assert len(programs)==3 and len(model.calls)==3
    values={"first":[],"vote":[],"trigger":[],"repair":[],"text":[]}
    for x in tests:
        env=dict(zip(symbols(plan),x))
        votes=[predict(p,env) for p in programs]
        vote=next((v for v in votes if v is not None and votes.count(v)>=2),None)
        reuse=solve_count(plan,dict(zip(plan.names,x)))["value"]
        q=template.format(*x)
        current=answer(q)
        if current["status"]=="SOLVED":
            assert verify_answer(q,current)
        values["first"].append(votes[0])
        values["vote"].append(vote)
        # Intervention only if at least two candidates matched on a wrong answer.
        values["trigger"].append(reuse if lab["shared"] else vote)
        values["repair"].append(reuse)
        values["text"].append(current.get("value"))
    return dict(name=name,calls=model.calls,question=question,lab=lab,
                hashes=digest(tests),values=values,group="counts",
                direct=direct_guess,direct_call=direct.call,example_value=one["value"])


def main():
    assert __debug__
    emit("env",os=sys.platform,cpu=os.cpu_count(),python=sys.version.split()[0],gpu="NOT_RUN")
    for name,template in TEMPLATES.items():
        r=answer(template.format(*rows(name)[0]))
        assert r["status"]=="SOLVED",(name,r)
    frozen={}
    with TemporaryDirectory() as tmp,runtime(Path(tmp)):
        for name in TEMPLATES:
            entry=compute(name)
            frozen[name]=entry
            emit("choice",**entry)
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r035.json"
    with path.open("xb") as f:
        f.write(canonical(frozen).encode())
    emit("frozen",sha=digest(frozen),tasks=len(frozen))
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
        f.write("fingerprint="+digest(frozen)+"\n")


if __name__=="__main__":
    main()

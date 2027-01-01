"""Freeze decisions before the separate grading process. No imports from the grader."""
import sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from tempfile import TemporaryDirectory
from speed_r008 import request,runtime,emit,ms,monotonic
from speed_domains17 import TASKS,inputs
from axi.task import canonical,digest,parse
from axi.zero_selfcheck import decide,normalize
from axi.backend40 import ERRORS

def generate(name,role,witness=None):
    description,shape,domain=TASKS[name]
    fields={k:("integer" if type(d[0]) is int else "list of strings" if d[0]=="words" else "list of integers") for k,d in domain.items()}
    intro=["Solve directly. Pay attention to the input names.",
           "Develop your own solution from the definition. Check edge cases before returning.",
           "Find a correct general expression. Check this possible input privately: "+str(witness)][role]
    message=("Return JSON with one string field expression containing a single pure Python expression. "
             "Use exact input names. No assignment, imports, attributes, sets, generators, lambda, or tuples. "
             "Only integer arithmetic + - * // %, indexing, slices, comparisons, conditional expressions, "
             "list comprehensions and these functions: len, sum, sorted, min, max, abs, range, distinct, strip, lower, count. "
             "distinct takes a list and keeps first occurrences. count(list,item) counts occurrences. "
             "Use a list inside sum. "+intro+" Inputs: "+str(fields)+". Output: "+
             dict(int="integer",count="nonnegative integer",ints="list of integers",strings="list of strings")[shape]+". "+description)
    prompt="<|im_start|>user\n"+message+" /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    t=monotonic()
    reply=request("/completion",dict(prompt=prompt,n_predict=160,temperature=[0,.32,.18][role],
        seed=717+role,cache_prompt=False,stop=["<|im_end|>"],json_schema={"type":"object",
        "properties":{"expression":{"type":"string"}},"required":["expression"],"additionalProperties":False}))
    try:
        expression=parse(reply["content"])["expression"]
    except (ValueError,TypeError,KeyError):
        expression=""
    if type(expression) is not str or len(expression)>2048:
        expression=""
    emit("call",name=name,role=role,ms=ms(t),tokens=reply["timings"]["predicted_n"],
         prompt=digest(prompt),source=digest(expression))
    return expression


def controls():
    p=[dict(x=i) for i in (0,1,7)]
    def no_call(_):
        raise AssertionError("extra challenge")
    r,_=decide(" x+1","x+1",no_call,p,"count")
    assert r["selfcheck"]=="x + 1"
    r,m=decide("x","x+1",lambda x:"x+2",p,"count")
    assert not r["selfcheck"] and m["witness"]==0
    r,_=decide("x-1","x",lambda x:"x+0",p,"count")
    assert r["selfcheck"]=="x"
    r,_=decide("x+7","x+7",no_call,p,"count")
    assert r["selfcheck"]  # Even identical wrong answers can agree.
    for bad in ("x.method()", "__import__('sys')", "x.__class__"):
        try:
            normalize(bad)
        except ERRORS:
            continue
        raise AssertionError("unsafe normalization")
    emit("controls",split_hold=True,negative=True,shared_error_possible=True,unsafe_rejected=3)


def main():
    assert __debug__
    controls()
    emit("env",os=sys.platform,cpu=os.cpu_count(),python=sys.version.split()[0],gpu="NOT_RUN")
    plans={}
    with TemporaryDirectory() as tmp,runtime(Path(tmp)):
        for name,(_,shape,_) in TASKS.items():
            probes=inputs(name,"probe-017",48,True)
            sources=[]
            def get(role,witness=None):
                expr=generate(name,role,witness)
                sources.append(expr)
                return expr
            t=monotonic()
            routes,info=decide(get(0),get(1),lambda x:get(2,x),probes,shape)
            plans[name]=dict(routes=routes,sources=sources,info=info,probes=digest(probes))
            emit("choice",name=name,elapsed=ms(t),**plans[name])
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r017.json"
    with path.open("xb") as f:
        f.write(canonical(plans).encode())
    emit("frozen",sha=digest(plans),tasks=len(plans))
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
        f.write("fingerprint="+digest(plans)+"\n")

if __name__=="__main__":
    main()

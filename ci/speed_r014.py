"""R014: shared first generation, separate registries, no benchmark-time code execution."""
import sys,os,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from contextlib import chdir
from tempfile import TemporaryDirectory
from speed_r008 import emit,runtime,request,ms,monotonic
from speed_cases14 import TEXT,data,spec
from axi.__main__ import submit,solve,automatic,execute
from axi.backend40 import ERRORS
from axi.registry import extract,verify,change
from axi.zero_repair import diagnose,recover,hybrid
from axi.task import parse,digest
from axi.expression import Program

from axi.zero_extend import extend
ARMS=("first","generic","previous","repair")
GENERIC=("Retry: prior attempt failed execution or validation. Check all boundaries and input types. "
         "Avoid unsupported builtins. Use a list comprehension and len or sum for counting, "
         "never a generator. Use integer arithmetic only.")


def generate(name,pair,feedback,role):
    x,y=pair
    message=("Write exactly ONE expression for AXI. No statements. Use ONLY parameter names "
             "as written. No imports, attributes, lambdas, generators, sets, tuples, division /, "
             "or functions other than max, min, len, sum, lower, strip, distinct, sorted, range. "
             "Use // for integer division. Use [v for v in seq if v>0] for filtering; "
             "sum and len take a LIST. String operations are functions, e.g. lower(word). "
             "distinct(seq) keeps first occurrences. Use 0-based indexes. "
             "Do not include Markdown or assignment. Task: "+TEXT[name]+
             " Parameter types: "+str({k:type(v).__name__ for k,v in x.items()})+
             " Training example: "+str(x)+" gives "+str(y)+". Solve generally. "+feedback)
    prompt="<|im_start|>user\n"+message+" /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    start=monotonic()
    reply=request("/completion",dict(prompt=prompt,n_predict=144,temperature=0,seed=613,
            cache_prompt=False,stop=["<|im_end|>"],json_schema={"type":"object",
            "properties":{"expression":{"type":"string"}},
            "required":["expression"],"additionalProperties":False}))
    try:
        source=parse(reply["content"])["expression"]
        assert type(source) is str
    except (ValueError,KeyError,TypeError):
        source=""
    emit("call",name=name,role=role,ms=ms(start),expression=digest(source),
         tokens=reply["timings"]["predicted_n"],inputs=reply["timings"]["prompt_n"])
    return source


def register(name,source,train,gate):
    if not source or diagnose(source,train)["kind"]!="pass":
        return None,0
    job=submit(spec(name,train[0][0]))
    outcome=execute(job,lambda t:solve(t,None,{"expression":source}))
    assert outcome["events"][-1]["detail"]["artifact"]==digest({"value":train[0][1]})
    body=extract(job)
    node=(body["node"],body["version"])
    result=verify(*node,gate)
    if result["state"]!="validated":
        return None,result["passed"]
    assert result["passed"]==8
    change(*node,"promote","isolated R014 validation only")
    return node,8


def controls():
    def forbidden(_):
        raise AssertionError("unnecessary model")
    pairs=[[dict(x=i),i+1] for i in (1,4,7)]
    for src in ("  x+1 ","x-1"):
        answer,info=recover(src,pairs,forbidden)
        assert diagnose(answer,pairs)["kind"]=="pass" and info["calls"]==0
    bad,info=recover("x.bad()",pairs,lambda _: "x.bad()")
    assert bad is None and info["calls"]==1
    emit("controls",trim=True,operator=True,unsafe_rejected=True)


def plan(name,train):
    first=generate(name,train[0],"","first")
    reason=diagnose(first,train)["kind"]
    generic=first
    if reason!="pass":
        generic=generate(name,train[0],GENERIC,"generic")
    previous,_,_=hybrid(first,generic,train)
    start=monotonic()
    fixed,info=extend(first,generic,train)
    actions=[info["action"]]
    checked=info["tested"]
    emit("diagnosis",name=name,elapsed=ms(start),kind=reason,actions=actions,
         previous_failure=info["prior"],checked=checked,calls=int(reason!="pass"))
    return dict(first=first,generic=generic,previous=previous,repair=fixed)


def evaluate(name,node,tests,arm):
    correct=wrong=held=0
    t=monotonic()
    for x,y in tests:
        job=submit(spec(name,x))
        try:
            trace=automatic(job)["events"]
        except ERRORS:
            assert node and report(job)["events"][-1]["state"]=="FAILED"
            wrong+=1
            continue
        path=Path(".axi/workspaces")/job/"result.json"
        if node is None:
            assert trace[-1]["state"]=="HOLD" and not path.exists()
            held+=1
        else:
            meta=trace[-2]["detail"]
            assert meta["route"]=="L2" and meta["model_calls"]==0
            output=parse(path.read_bytes())
            assert digest(output)==trace[-1]["detail"]["artifact"]
            if digest(output)==digest({"value":y}):
                correct+=1
            else:
                wrong+=1
    emit("test",name=name,arm=arm,ok=correct,wrong=wrong,hold=held,ms=ms(t))
    if node:
        change(*node,"revoke","end of synthetic trial")
        assert automatic(submit(spec(name,tests[0][0])))["events"][-1]["state"]=="HOLD"


def main():
    assert __debug__
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        emit("env",os=sys.platform,python=sys.version.split()[0],cpu=os.cpu_count(),
             free_mb=shutil.disk_usage(home).free//1048576,gpu="NOT_RUN")
        controls()
        corpus={n:data(n) for n in TEXT}
        for arm in ARMS:
            (home/arm).mkdir()
        for n in ("parcel","billing","packing","stock","names"):
            candidate,info=extend("","",corpus[n][0])
            emit("probe",name=n,found=bool(candidate),**info)
        with runtime(home):
            plans={n:plan(n,train) for n,(train,_,_) in corpus.items()}
        # Freeze all candidates before consulting independent verification.
        nodes={}
        for n,(train,gate,tests) in corpus.items():
            for arm in ARMS:
                with chdir(home/arm):
                    source=plans[n][arm]
                    node,count=register(n,source,train,gate)
                    nodes[n,arm]=node
                    emit("registration",name=n,arm=arm,verified=count,active=bool(node),
                         train_ok=bool(source and diagnose(source,train)["kind"]=="pass"),
                         expression=digest(source),test_set=digest(tests))
        for n,(_,_,tests) in corpus.items():
            for arm in ARMS:
                with chdir(home/arm):
                    evaluate(n,nodes[n,arm],tests,arm)
        emit("complete",contracts=len(corpus),tests=20*4*len(corpus))

if __name__=="__main__":
    main()

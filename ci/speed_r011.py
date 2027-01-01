"""R011. Isolated AXI registries. No eval/exec of generated text."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from contextlib import chdir
from tempfile import TemporaryDirectory
from speed_r008 import emit,runtime,request,ms,monotonic
from speed_cases11 import TASKS,spec,expected
from axi.__main__ import submit,solve,automatic,execute
from axi.backend40 import ERRORS
from axi.storage import report
from axi.task import parse,digest
from axi.transform import run
from axi.registry import extract,verify,change
import os,shutil


class Local:
    model="qwen3-4b-q4km-local"
    transport=None

    def __init__(self,name=None,feedback=""):
        self.name=name
        self.feedback=feedback
        self.history=[]

    def generate(self,message):
        if self.name:
            # One public training example, independent of the held-out value.
            example=TASKS[self.name][2][0]
            message=("Write exactly ONE expression for AXI. No statements. Use ONLY parameter names "
                     "as written. No imports, attributes, lambdas, generators, sets, tuples, division /, "
                     "or functions other than max, min, len, sum, lower, strip, distinct, range. "
                     "Use // for integer division. Use [v for v in seq if v>0] for filtering; "
                     "sum and len take a LIST. String operations are functions, e.g. lower(word). "
                     "distinct(seq) keeps first occurrences. Use 0-based indexes. "
                     "Do not include Markdown or assignment. Task: "+TASKS[self.name][0]+
                     " Parameter types: "+str({k:type(v).__name__ for k,v in example.items()})+
                     " Training example: "+str(example)+" gives "+str(expected(self.name,example))+
                     ". Solve generally. "+self.feedback)
        prompt="<|im_start|>user\n"+message+" /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
        start=monotonic()
        reply=request("/completion",dict(prompt=prompt,n_predict=144,temperature=0,seed=613,
            cache_prompt=False,stop=["<|im_end|>"],json_schema={"type":"object",
            "properties":{"expression":{"type":"string"}},
            "required":["expression"],"additionalProperties":False}))
        ts=reply["timings"]
        self.history.append(dict(ms=ms(start),prompt=digest(prompt),answer=digest(reply["content"]),
            tokens=ts["predicted_n"],inputs=ts["prompt_n"]))
        return parse(reply["content"])


def attempt(name,i,source=None,feedback=''):
    t=monotonic()
    obj=spec(name,i)
    job=submit(obj)
    local=Local(name,feedback)
    def choose(task,model,db):
        return run(task,model,automatic=True,connection=db)
    try:
        if source is None:
            result=execute(job,choose,select_model=lambda family:local)
        else:
            result=execute(job,lambda task:solve(task,None,{"expression":source}))
    except ERRORS as err:
        if len(local.history)!=1:
            raise
        assert report(job)["events"][-1]["state"]=="FAILED"
        return job,dict(status="rejected",reason=type(err).__name__,detail=str(err)[:80],route="L3",
                        usage=local.history,total=ms(t))
    event=result["events"][-1]
    assert event["state"]=="COMPLETED"
    art=parse((Path(".axi/workspaces")/job/"result.json").read_bytes())
    assert digest(art)==event["detail"]["artifact"]
    meta=result["events"][-2]["detail"]
    assert meta["route"] in ("L1","L2","L3") and len(local.history)==int(meta["route"]=="L3")
    elapsed=ms(t)
    ok=digest(art)==digest({"value":expected(name,obj["case"])})
    return job,dict(status="correct" if ok else "wrong",output=digest(art),route=meta["route"],
                    expression=digest(meta["plan"]["expression"]),usage=local.history,total=elapsed)


def learn(name,manual,feedback=''):
    t=monotonic()
    job,r=attempt(name,0,TASKS[name][1] if manual else None,feedback)
    assert r["route"]==("L1" if manual else "L3")
    passed=False
    verified=0
    node=None
    if r["status"]=="correct":
        body=extract(job)
        node=(body["node"],body["version"])
        probes=[[x,expected(name,x)] for x in TASKS[name][2][1:6]]
        check=verify(*node,probes)
        verified=check["passed"]
        if check["state"]=="validated":
            change(*node,"promote","temporary public R011 benchmark")
            passed=True
    emit("learn" if not feedback else "retry",name=name,manual=manual,passed=passed,verified=verified,seed=r,ms=ms(t))
    return node if passed else None


def hold(name,variant):
    obj=spec(name,6)
    if variant=="policy":
        obj["objective"]+=" New revision: a different rule is requested."
        obj["requirements"][0]["text"]=obj["objective"]
    if variant=="environment":
        obj["environment_fingerprint"]="other"
    job=submit(obj)
    event=automatic(job)["events"][-1]
    assert event["state"]=="HOLD" and "artifact" not in event["detail"]
    assert not (Path(".axi/workspaces")/job/"result.json").exists()
    emit("control",name=name,variant=variant,reason=event["detail"]["reason"])


def main():
    assert __debug__
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        emit("env",os=sys.platform,python=sys.version.split()[0],cpu=os.cpu_count(),
             free_mb=shutil.disk_usage(home).free//1048576,gpu="NOT_RUN")
        for arm in ("always","zero","review"):
            (home/arm).mkdir()
        with chdir(home/"zero"):
            for name in TASKS:
                hold(name,"cold")
        with chdir(home/"review"):
            reviewed={n:learn(n,True) for n in TASKS}
            assert all(reviewed.values())
        with runtime(home):
            warm=Local()
            warm.generate("Return an expression for x plus one.")
            emit("warm",usage=warm.history)
            with chdir(home/"zero"):
                nodes={n:learn(n,False) for n in TASKS}
                for name in TASKS:
                    if not nodes[name]:
                        nodes[name]=learn(name,False,"Retry: prior attempt failed execution or validation. "
                            "Check all boundaries and input types. Avoid unsupported builtins. "
                            "Use a list comprehension and len or sum for counting, "
                            "never a generator. Use integer arithmetic only.")
            for i in range(6,12):
                for j,name in enumerate(TASKS):
                    arms=["always","zero","review"]
                    offset=(i+j)%3
                    for arm in arms[offset:]+arms[:offset]:
                        with chdir(home/arm):
                            _,row=attempt(name,i)
                        expected_route="L2" if arm=="review" or (arm=="zero" and nodes[name]) else "L3"
                        assert row["route"]==expected_route
                        emit("trial",arm=arm,name=name,i=i,**row)
        for arm,group in (("review",reviewed),("zero",nodes)):
            with chdir(home/arm):
                for name,node in group.items():
                    if not node:
                        continue
                    job=submit(spec(name,11))
                    r=automatic(job)
                    assert r["events"][-2]["detail"]["route"]=="L2"
                    assert not r["events"][-2]["detail"]["model_calls"]
                    hold(name,"policy")
                    hold(name,"environment")
                    change(*node,"revoke","end of fixture")
                    hold(name,"revoked")
        emit("complete",trials=72,reviewed=len(reviewed),learned=sum(bool(v) for v in nodes.values()))


if __name__=="__main__":
    main()

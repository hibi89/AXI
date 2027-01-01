"""Freeze decisions before the separate grading process. No imports from the grader."""
import sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from tempfile import TemporaryDirectory
from speed_r008 import request,runtime,emit,ms,monotonic
from zero_domains30 import TASKS,inputs,TEXT
from axi.zero import answer,verify_answer
from axi.expression import Program
from axi.task import canonical,digest,parse
from axi.zero_selfcheck import decide,normalize
from axi.backend40 import ERRORS

from axi.zero_recheck import recheck
from axi.zero_selfcheck import screen
from axi.zero_discover import discover
from axi.zero_review import review
from axi.zero_recheck import variations
from axi.zero_lower import as_predicate,repair


def generate(name,role,witness=None):
    description,shape,domain=TASKS[name]
    fields={k:("integer" if type(d[0]) is int else "list of strings" if d[0]=="words" else "list of integers") for k,d in domain.items()}
    intro=["Solve directly. Pay attention to the input names.",
           "Develop your own solution from the definition. Check edge cases before returning.",
           "Find a correct general expression. Check this possible input privately: "+str(witness),""][role]
    message=("Return JSON with one string field expression containing a single pure Python expression. "
             "Use exact input names. No assignment, imports, attributes, sets, generators, lambda, or tuples. "
             "Only integer arithmetic + - * // %, indexing, slices, comparisons, conditional expressions, "
             "list comprehensions and these functions: len, sum, sorted, min, max, abs, range, distinct, strip, lower, count. "
             "distinct takes a list and keeps first occurrences. count(list,item) counts occurrences. "
             "Use a list inside sum. "+intro+" Inputs: "+str(fields)+". Output: "+
             dict(int="integer",count="nonnegative integer",ints="list of integers",strings="list of strings")[shape]+". "+description)
    if role==3:
        message=("Return JSON with one string field expression. Invent a mathematical check for a proposed output named result, "
                 "a single Python boolean expression involving result and the input. It must hold for every correct result including edge cases "
                 "and reject plausible wrong results. No assignment, imports, methods, lambda or sets. Use integer arithmetic, comparisons, "
                 "indexing, slices, list comprehensions and only len, abs, min, max, sum, sorted, range, all, any. "
                 "Inputs: "+str(fields)+". result is "+dict(int="an integer",count="a nonnegative integer",ints="a list of integers")[shape]+". "+description)
    prompt="<|im_start|>user\n"+message+" /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    t=monotonic()
    reply=request("/completion",dict(prompt=prompt,n_predict=160,temperature=[0,.32,.18,0][role],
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


from axi.zero_counter import tiny,interval,challenge as counter

def blind(name,batch,reverse):
    task=TASKS[name][0]
    order=batch[::-1] if reverse else batch
    intro=("Trace each small example by hand, respecting exact boundaries." if reverse else
           "Calculate the numerical result separately for each example. Count directly.")
    message=(intro+" Return a JSON object with key answers, a list of exactly "+str(len(batch))+
             " integers matching input order, no expressions. "+task+" Inputs: "+str(order))
    prompt="<|im_start|>user\n"+message+" /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    t=monotonic()
    reply=request("/completion",dict(prompt=prompt,n_predict=96,temperature=0,seed=932+int(reverse),
         cache_prompt=False,stop=["<|im_end|>"],json_schema={"type":"object","properties":{
         "answers":{"type":"array","items":{"type":"integer"},"minItems":len(batch),"maxItems":len(batch)}},
         "required":["answers"],"additionalProperties":False}))
    try:
        result=parse(reply["content"])["answers"]
        if type(result) is not list or len(result)!=len(batch) or any(type(v) is not int for v in result):
            result=[]
    except (ValueError,TypeError,KeyError):
        result=[]
    emit("call",name=name,role=4+int(reverse),ms=ms(t),tokens=reply["timings"]["predicted_n"],
         prompt=digest(prompt),source=digest(result))
    return result[::-1] if reverse else result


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
    q=[dict(x=i) for i in range(12)]
    def test(r):
        return discover(["x","x+1"],r,q,"count",["x"])
    assert test("result == x")[0]=="x"
    for r in ["True","result","__import__('os')","result==result","1//0"]:
        assert test(r)[0] is None
    assert test("result == x+1")[0]=="x + 1"  # false hypotheses remain possible
    z=[dict(x=i) for i in range(12,24)]
    def adjudicate(rule):
        return review(["x","x+0"],rule,q,z,"count",["x"])
    assert adjudicate("result > x")[1]["action"]=="boundary"
    assert adjudicate("result == x and result != 7")[1]["action"]=="drop_clause"
    assert adjudicate("True")[1]["action"]=="unusable"
    assert adjudicate("result == x and x < 12")[1]["action"]=="new_conflict"
    assert adjudicate("__import__('sys')")[1]["action"]=="unusable"
    bounds={"x":(0,30)}
    anchors=tiny(bounds)
    guesses=[[x["x"] for x in anchors]]*2
    def verify(mock):
        return counter("x + 1","x + 1","agreement","count",bounds,q,z,anchors,mock,None,[])
    assert verify(guesses)[1]["action"]=="anchor_edit"
    assert verify([guesses[0],[]])[0]=="x + 1"
    assert interval("after zero through tick n inclusive",{"n":(1,30)})[0]=="n"
    assert interval("zero through tick n inclusive",{"n":(1,30)})[0] is None
    emit("controls",split_hold=True,negative=True,shared_error_possible=True,unsafe_rejected=3)


def main():
    assert __debug__
    controls()
    emit("env",os=sys.platform,cpu=os.cpu_count(),python=sys.version.split()[0],gpu="NOT_RUN")
    plans={}
    with TemporaryDirectory() as tmp,runtime(Path(tmp)):
        for name,(_,shape,fields) in TASKS.items():
            probes=inputs(name,"probe-030",48,True)
            anchors=tiny(fields)
            key,edges=interval(TASKS[name][0],fields)
            guesses=[blind(name,anchors,r) for r in (False,True)]
            rule=generate(name,3)
            sources=[generate(name,0),generate(name,1),generate(name,2,probes[0])]
            base,info=recheck(sources,probes,shape,fields)
            auto,audit=discover(sources,rule,probes,shape,fields)
            routes=dict(first=sources[0],retry=next((s for raw in sources if (s:=screen(raw,probes,shape)[0])),None),
                        base=base,auto=auto,strict=auto if audit["state"]=="selected" else None)
            lowered=as_predicate(rule)
            routes["revised"],audit["revision"]=repair(sources,lowered,probes,shape,fields)
            audit["lowered"]=lowered
            used=set(map(digest,probes))
            for batch in variations(probes,fields).values():
                used.update(map(digest,batch))
            check=inputs(name,"confirm-030",48,False,used)
            routes["review"],audit["review"]=review(sources,lowered,probes,check,shape,fields)
            audit["confirm"]=digest(check)
            routes["counter"],audit["counter"]=counter(routes["review"],base,info["mode"],shape,fields,
                probes,check,anchors,guesses,key,edges)
            audit["blind"]=dict(anchors=anchors,predictions=guesses,key=key,edges=edges)
            plans[name]=dict(routes=routes,sources=sources,rule=rule,info=info,audit=audit,probes=digest(probes))
            emit("choice",name=name,**plans[name])
    # No tokens generated after this point. Run the actual text-only entry point.
    for name,(_,shape,fields) in TASKS.items():
        probes=inputs(name,"probe-030",48,True)
        used=set(map(digest,probes))
        for batch in variations(probes,fields).values():
            used.update(map(digest,batch))
        check=inputs(name,"confirm-030",48,False,used)
        used.update(map(digest,check))
        for batch in variations(check,fields).values():
            used.update(map(digest,batch))
        blind_data=plans[name]["audit"]["blind"]
        used.update(map(digest,blind_data["anchors"]+blind_data["edges"]))
        items=inputs(name,"score-030",64,False,used)
        values=[]
        verdicts=[]
        proofs=[]
        times=[]
        for x in items:
            q=TEXT[name].format(**x)
            t=monotonic()
            result=answer(q)
            times.append(ms(t))
            if result["status"]=="SOLVED":
                assert verify_answer(q,result)
                assert result["audit"]["model"]=="off"
                values.append(result["value"])
                verdicts.append("solved")
                proofs.append(digest(result))
            else:
                values.append(None)
                verdicts.append(result["reason"])
        data=dict(values=values,inputs=digest(items),verdicts=verdicts,proofs=digest(proofs),times=times)
        plans[name]["text"]=data
        emit("text",name=name,**data)
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r030.json"
    with path.open("xb") as f:
        f.write(canonical(plans).encode())
    emit("frozen",sha=digest(plans),tasks=len(plans))
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
        f.write("fingerprint="+digest(plans)+"\n")

if __name__=="__main__":
    main()

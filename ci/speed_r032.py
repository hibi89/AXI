"""Three local formula proposals plus a fourth, isolated constraint proposal."""
import os,sys,re,json
from pathlib import Path
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.task import canonical,digest,parse
from axi.zero import answer,verify_answer
from axi.zero_lang import extract
from axi.zero_engine import Plan,Hold,need,solve_plan
from axi.zero_lab import symbols,parse_program
from speed_r008 import request,runtime,emit,ms,monotonic
from zero_domains32 import TEMPLATES,rows


class Caller:
    def __init__(self):
        self.calls=[]

    def generate(self,message,key="expression"):
        index=len(self.calls)
        prompt="<|im_start|>user\n"+message+"<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
        t=monotonic()
        reply=request("/completion",dict(prompt=prompt,n_predict=112,temperature=(0,.25,.1,0)[index],
            seed=839+index,cache_prompt=False,stop=["<|im_end|>"],json_schema={"type":"object",
            "properties":{key:{"type":"string"}},"required":[key],"additionalProperties":False}))
        try:
            data=parse(reply["content"])
        except (ValueError,TypeError):
            data={}
        self.calls.append(dict(ms=ms(t),tokens=reply["timings"]["predicted_n"],
                               prompt=digest(prompt),output=digest(data),key=key))
        return data


def describe(q,plan,model):
    mapping=json.dumps(dict(zip(symbols(plan),plan.names)),ensure_ascii=False)
    prompt=("Return JSON with one string field contract. Extract the units consumed by ONE finished kit. "
            "Variables for inventory: "+mapping+". Syntax: a:2,b:1 means use two a AND one b. "
            "a/b:3 means use three in total, drawn individually from a or b. "
            "a:1,b:1,a/b:1 means take one of each AND another from either. "
            "a:1,b:2|a:2,b:1 means two alternative whole recipes. "
            "Output only this notation. No stock counts or explanations. Input: "+
            json.dumps(q,ensure_ascii=False)+" /no_think")
    data=model.generate(prompt,"contract")
    if type(data) is dict and type(data.get("contract")) is str:
        return data["contract"][:1024]
    return ""


def proposed(raw,names):
    need(0<len(raw)<=512,"contract")
    options=[]
    for part in raw.replace(" ","").split("|"):
        group={}
        for term in part.split(","):
            m=re.fullmatch(r"([a-h](?:/[a-h])*):([1-9][0-9]{0,5})",term)
            need(m,"syntax")
            letters=m[1].split("/")
            need(len(set(letters))==len(letters),"repeat")
            bits=sum(1<<(ord(c)-97) for c in letters)
            need(bits<1<<len(names) and bits not in group,"unknown")
            group[bits]=int(m[2])
        options.append(group)
    if len(options)==1:
        return Plan(names,slots=tuple(sorted(options[0].items())))
    need(len(options)==2 and all(k.bit_count()==1 for x in options for k in x),"alternative")
    return Plan(names,recipes=tuple(tuple(g.get(1<<i,0) for i in range(len(names))) for g in options))


def compute(name,model):
    template=TEMPLATES[name]
    initial,*tests=rows(name)
    q=template.format(*initial)
    plan,stock=extract(q)
    assert tuple(stock.values())==initial
    result=answer(q,challenge_model=model)
    assert verify_answer(q,result)
    # No guesses, certificates or feedback given to the fourth call.
    raw=describe(q,plan,model)
    try:
        guessed=proposed(raw,plan.names)
    except Hold:
        guessed=None
    data=result["lab"]
    programs=[]
    for expression in data["model_candidates"]:
        try:
            programs.append(parse_program(expression,symbols(plan)))
        except (ValueError,TypeError,RecursionError,SyntaxError,OverflowError):
            programs.append(None)
    assert len(programs)==3 and len(model.calls)==4
    groups={"first":[],"vote":[],"contract":[],"text":[],"repair":[]}
    for x in tests:
        values=[]
        for p in programs:
            try:
                y=p.run(dict(zip(symbols(plan),x))) if p else None
                values.append(y if type(y) is int else None)
            except (ValueError,TypeError,ArithmeticError,KeyError,RecursionError):
                values.append(None)
        groups["first"].append(values[0])
        vote=next((v for v in values if v is not None and values.count(v)>=2),None)
        groups["vote"].append(vote)
        supply=dict(zip(plan.names,x))
        groups["contract"].append(solve_plan(guessed,supply)["value"] if guessed else None)
        question=template.format(*x)
        actual=answer(question)
        if actual["status"]=="SOLVED":
            assert verify_answer(question,actual)
        groups["text"].append(actual.get("value"))
        # Freeze the replacement derived solely at the example, then transfer it.
        groups["repair"].append(solve_plan(plan,supply)["value"])
    return dict(name=name,calls=model.calls,question=q,lab=data,raw=raw,match=guessed==plan,
                hashes=digest(tests),values=groups)


def main():
    assert __debug__
    emit("env",os=sys.platform,cpu=os.cpu_count(),python=sys.version.split()[0],gpu="NOT_RUN")
    for name,template in TEMPLATES.items():
        r=answer(template.format(*rows(name)[0]))
        assert r["status"]=="SOLVED",(name,r)
    frozen={}
    with TemporaryDirectory() as tmp,runtime(Path(tmp)):
        for name in TEMPLATES:
            data=compute(name,Caller())
            frozen[name]=data
            emit("choice",**data)
    path=Path(os.environ["RUNNER_TEMP"])/"axi-r032.json"
    with path.open("xb") as f:
        f.write(canonical(frozen).encode())
    emit("frozen",sha=digest(frozen),tasks=len(frozen))
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
        f.write("fingerprint="+digest(frozen)+"\n")


if __name__=="__main__":
    main()

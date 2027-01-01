"""Exercise the pinned ZIP through its own API. Grading happens in a later process."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import hashlib
import json
import os
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from zero_domains42 import KITS,ALL,DIRECT,rows

ZIP="9842b4bb90705bc90be9dde482e2624763d187ecb2c5ab866291cd5e5a0d6953"


LEGACY=ROOT/"zero-dist"/"1.0"/"AX-ZERO.zip"


def archive(home,dist=LEGACY,expected_sha=ZIP):
    assert hashlib.sha256(dist.read_bytes()).hexdigest()==expected_sha
    entry=home/"AX-ZERO.pyz"
    with ZipFile(dist) as package:
        entry.write_bytes(package.read(entry.name))
    # The external server harness imports the checkout. Do not let those modules
    # shadow AX ZERO or its dependencies when the customer copy is evaluated.
    for key in list(sys.modules):
        if key=="axi" or key.startswith("axi."):
            del sys.modules[key]
    sys.path.insert(0,str(entry))
    from axi import zero,zero_lab,zero_active,zero_counts,zero_engine,zero_lang,zero_induce,model,expression,task
    for mod in (zero,zero_lab,zero_active,zero_counts,zero_engine,zero_lang,zero_induce,model,expression,task):
        assert str(entry) in mod.__file__,mod.__file__
    return zero,zero_lab


def predict(trial,x):
    try:
        answer=trial(x)
        return answer if type(answer) is int else None
    except (ValueError,TypeError,KeyError,ArithmeticError,RecursionError):
        return None


def solve(zero,lab,name,model,templates=ALL,samples=rows):
    from axi.task import digest
    questions=templates[name]
    start,*tests=samples(name)
    q=questions.format(*start)
    initial=zero.answer(q,challenge_model=model)
    sig=dict(name=name,q=q,inputs=digest(tests),status=initial["status"],reason=initial.get("reason"))
    fresh=[]
    for x in tests:
        text=questions.format(*x)
        answer=zero.answer(text)
        if answer["status"]=="SOLVED":
            assert zero.verify_answer(text,answer)
        fresh.append(answer.get("value"))
    values=dict(text=fresh)
    if initial["status"]=="SOLVED":
        assert zero.verify_answer(q,initial)
        result=initial["lab"]
        forms=result["model_candidates"]
        assert len(forms)==3
        proposals=[]
        for source in forms:
            try:
                p=lab.compile_trial(source,len(start))
            except (ValueError,TypeError,ArithmeticError,SyntaxError,RecursionError):
                p=None
            proposals.append(p)
        votes=[]
        for x in tests:
            guesses=[predict(p,x) for p in proposals]
            votes.append(next((g for g in guesses if g is not None and guesses.count(g)>=2),None))
        repaired=[]
        methods=[]
        for offset in (0,32):
            varied=zero.answer(q,formulas=forms,vary=tests[offset:offset+32])
            assert zero.verify_answer(q,varied)
            assert varied["lab"]["shared"]==result["shared"]
            for item in varied["variations"]:
                repaired.append(item["value"])
                methods.append(item["method"])
        values.update(vote=votes,trigger=repaired if result["shared"] else votes,repair=repaired)
        sig.update(forms=forms,shared=result["shared"],tests=result["tested"],
                   active=result["active"],methods=methods)
        if "sequence" in result:
            from axi.zero_process import extrapolate,line_points
            assert not set(tests)&{(n,) for n in line_points()}
            hypothesis=result["sequence"]
            sig["sequence"]=hypothesis
            values["sequence"]=[extrapolate(hypothesis,n) if hypothesis["status"]=="checked" else None
                                for n, in tests]
    else:
        values.update(vote=[None]*64,trigger=[None]*64,repair=[None]*64)
    return dict(**sig,values=values)


def main(templates=ALL,samples=rows,dist=LEGACY,pin=ZIP,stem="axi-r042",translate=None):
    assert __debug__
    from speed_r008 import runtime,emit
    from speed_r032 import Caller
    from speed_r035 import Direct
    with TemporaryDirectory() as tmp:
        directory=Path(tmp)
        zero,lab=archive(directory,dist,pin)
        from axi.task import digest,canonical
        emit("env",os=sys.platform,zip=pin,gpu="NOT_RUN",python=sys.version.split()[0])
        data={}
        with runtime(directory):
            for name,template in templates.items():
                caller=Caller()
                entry=solve(zero,lab,name,caller,templates,samples)
                calls=[dict(us=round(c["ms"]*1000),**{k:v for k,v in c.items() if k!="ms"}) for c in caller.calls]
                if entry["status"]=="SOLVED":
                    assert len(calls)==3
                else:
                    assert not calls
                direct=[]
                examples=samples(name)[1:]
                for idx in DIRECT:
                    # Identical full numerical question, including the external set.
                    question=template.format(*examples[idx])
                    if translate:
                        question=translate(zero,question)
                    model=Direct()
                    try:
                        reply=model.generate(zero.propose_prompt(question))
                    except (TypeError,ValueError,RecursionError):
                        reply={}
                    value=reply.get("value") if type(reply) is dict else None
                    direct.append(dict(i=idx,v=value if type(value) is int else None,
                                       us=round(model.call["ms"]*1000),tokens=model.call["tokens"],
                                       prompt=model.call["prompt"],output=model.call["output"]))
                entry.update(proposals=calls,direct=direct)
                emit("choice",**entry)
                data[name]=entry
        path=Path(os.environ["RUNNER_TEMP"])/(stem+".json")
        with path.open("xb") as f:
            f.write(canonical(data).encode())
        emit("frozen",sha=digest(data),tasks=len(data))
        with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f:
            f.write("fingerprint="+digest(data)+"\n")


if __name__=="__main__":
    main()

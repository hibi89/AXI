"""Run both customer zipapps. No answer keys, per-task dispatch, or grading logic.

An in-memory policy sees the request and one ungraded profile once. Once frozen
it processes all 64 data variations without a model. Predictions may also be
rebuilt exactly from the archived proposal calls on another machine.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from contextlib import nullcontext
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import argparse,hashlib,json,os,platform
from speed_r042 import archive
from speed_r008 import runtime,emit,SHA
from zero_work_caller import Caller
from cases_r055 import panel,inputs

OLD="67f76a9fccca9bd1c50847dbea7d4e775211b5859145efcf0e4bb0344bf78b78"
NEW="afa9160e9a2b930091353368fe27a8f13466272011b1c7a192bf76f4b5297fe9"
ARMS=("previous","proposal","witness_only","reject","offline","corrected")


def compact(answer):
    if answer.get("value") is None:
        return None
    return dict(value=answer["value"],selected=answer.get("selected"))


def old_runs(folder,panel_data):
    folder.mkdir()
    zero,_=archive(folder,ROOT/"zero-dist"/"AX-ZERO.zip",OLD)
    out={}
    for name,q,source,fields in panel_data:
        profile,tables=inputs(source,fields)
        results=[]
        for table in tables:
            ans=zero.answer(q+"\n"+table)
            if ans["status"]=="SOLVED":
                assert zero.verify_answer(q+"\n"+table,ans)
            results.append(compact(ans))
        out[name]=results
    return out


class Replay:
    def __init__(self,previous):
        self.previous=previous
        self.calls=[]

    def generate(self,message):
        from axi.task import digest
        record=self.previous[len(self.calls)]
        assert record["prompt"]==digest(message)
        assert record["output"]==digest(record["reply"])
        self.calls.append(record)
        return record["reply"]


def once(q,profile,tables,model):
    from axi.zero_work import Session,verify
    from axi.zero_work_schema import Hold
    t=perf_counter_ns()
    try:
        s=Session(q,profile,model=model)
    except Hold as err:
        return {"reason":str(err)},[None]*len(tables),[int((perf_counter_ns()-t)//1000),0]
    info=dict(guide=s.guide,audit=s.audit,model=s.model,reading=s.reading)
    if s.reading:
        info["reason"]="model"
    if s.certificate()["status"]=="SOLVED":
        assert verify(q,profile,s.certificate(),draft=s.draft)
    end=perf_counter_ns()
    replies=[s.apply(data) for data in tables]
    reasons=[r["reason"] for r in replies if r["status"]=="HOLD"]
    if reasons:
        info["holds"]={k:reasons.count(k) for k in sorted(set(reasons))}
    return info,[compact(r) for r in replies],[(end-t)//1000,(perf_counter_ns()-end)//1000]


def predict(name,q,source,fields,previous,model):
    from axi.task import digest
    from axi.zero_work_schema import normalize,table,Hold
    from axi.zero_work_learn import candidate,first_answer
    profile,tables=inputs(source,fields)
    corrected,answers,latency=once(q,profile,tables,model)
    offline,local,timing=once(q,profile,tables,None)
    assert model.calls and len(model.calls)<=3
    schema,_=normalize(table(profile))
    proposal=None
    try:
        proposal=candidate(model.calls[0]["reply"],schema)
    except Hold:
        pass
    initial=[]
    for data in tables:
        check,rows=normalize(table(data))
        assert schema==check
        initial.append(compact(first_answer(proposal,rows)) if proposal else None)
    audit=corrected.get("audit",{})
    refuted=bool(audit.get("counterexample")) and not corrected.get("reading")
    outputs=dict(previous=previous,proposal=initial,
                 witness_only=answers if refuted else initial,
                 reject=initial if audit.get("decision")=="consistent" and not corrected.get("reading") else [None]*64,
                 offline=local,corrected=answers)
    record=dict(name=name,request=q,source=source,profile=profile,datasets=digest(tables),calls=model.calls,
                proposal=proposal,policy=corrected,offline=digest(offline),offline_reason=offline.get("reason"),
                outputs={k:digest(v) for k,v in outputs.items()})
    return record,outputs,{"model_us":latency,"local_us":timing}


def from_report(path):
    rows=[json.loads(line) for line in Path(path).read_bytes().splitlines()]
    expected=[r["result"] for r in rows if r["case"]=="prediction"]
    seals=[r for r in rows if r["case"]=="frozen"]
    from axi.task import digest
    assert len(seals)==1 and seals[0]["sha"]==digest(expected)
    return expected

def run(panel_data,expected=None):
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        values=old_runs(home/"old",panel_data)
        work=home/"new"
        work.mkdir()
        archive(work,ROOT/"zero-dist"/"1.3"/"AX-ZERO.zip",NEW)
        from axi import zero_work,zero_work_learn,zero_work_read,zero_work_model,zero_work_schema
        from axi.task import digest
        for m in (zero_work,zero_work_learn,zero_work_read,zero_work_model,zero_work_schema):
            assert str(work/"AX-ZERO.pyz") in m.__file__
        if expected is not None:
            assert [x[0] for x in panel_data]==[v["name"] for v in expected]
        records=[]
        outputs={}
        with (runtime(home) if expected is None else nullcontext()):
            for i,(name,q,source,fields) in enumerate(panel_data):
                model=Caller(3) if expected is None else Replay(expected[i]["calls"])
                rec,out,us=predict(name,q,source,fields,values[name],model)
                if expected is None:
                    emit("prediction",result=rec,**us)
                else:
                    assert digest(expected[i])==digest(rec),name
                records.append(rec)
                outputs[name]=out
        return records,outputs


def variations(path):
    texts={r["name"]:r["text"] for r in map(json.loads,Path(path).read_bytes().splitlines())
           if r["case"]=="paraphrase"}
    result=[(k,texts[k],s,f) for k,_,s,f in panel() if k in texts]
    assert len(result)==len(texts)==29
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--replay",type=Path)
    parser.add_argument("--words",type=Path)
    args=parser.parse_args()
    assert __debug__
    if not args.replay:
        assert os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    panel_data=variations(args.words) if args.words else list(panel())
    emit("env",os=sys.platform,python=platform.python_version(),cpu=os.cpu_count(),threads=4,gpu="NOT_RUN",
         old=OLD,new=NEW,model=SHA if not args.replay else "REPLAY",tasks=len(panel_data))
    expected=from_report(args.replay) if args.replay else None
    records,out=run(panel_data,expected)
    from axi.task import canonical,digest
    if expected is not None:
        emit("work_replay",sha=digest(records),count=len(records),os=sys.platform)
        return
    raw=canonical(records).encode()
    target=Path(os.environ["RUNNER_TEMP"])/"axi-r055.json"
    with target.open("xb") as f:
        f.write(raw)
    assert hashlib.sha256(raw).hexdigest()==digest(records)
    emit("frozen",sha=digest(records),count=len(records),os=sys.platform,calls=sum(len(r["calls"]) for r in records))
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as gate:
        gate.write("fingerprint="+digest(records)+"\n")


if __name__=="__main__":
    main()

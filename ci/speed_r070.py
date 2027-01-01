"""Run three customer zipapps. No answer keys, per-task dispatch, or grading logic.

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
from cases_r070 import tasks,inputs,written
from speed_r055 import OLD,Replay,compact,from_report,once
PRIOR="2a9b1e56699079ffe0728a7fc5975086a0e18503a87f0d276b3edf778b0cb337"
NEW="45fd218c2bf3940e8083535b38beb811e93e00a32b7949f17f45fa634359e245"
ARMS=("previous","prior","proposal","witness_only","reject","offline","corrected")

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


def prior_runs(folder,panel_data):
    folder.mkdir()
    archive(folder,ROOT/"zero-dist"/"1.6"/"AX-ZERO.zip",PRIOR)
    from axi import zero_work
    assert str(folder/"AX-ZERO.pyz") in zero_work.__file__
    result={}
    for name,q,source,fields in panel_data:
        profile,tables=inputs(source,fields)
        info,replies,times=once(q,profile,tables,None)
        result[name]=replies
    return result


def predict(name,q,source,fields,previous,prior,model):
    from axi.task import digest
    from axi.zero_work_schema import normalize,table,Hold
    from axi.zero_work_learn import candidate,first_answer
    profile,tables=inputs(source,fields)
    corrected,answers,latency=once(q,profile,tables,model)
    offline,local,timing=once(q,profile,tables,None)
    assert len(model.calls)<=3
    # Input failures before a model is called count as holds on every arm,
    # including the raw proposal. Preserve the original unit, even if unknown.
    try:
        schema,_=normalize(table(profile))
    except Hold as exc:
        assert not model.calls and corrected.get("reason")==str(exc)
        assert all(v is None for v in answers+local)
        schema=None
    if schema is not None:
        assert model.calls or corrected.get("reason")=="input"
    proposal=None
    try:
        proposal=candidate(model.calls[0]["reply"],schema) if model.calls else None
    except Hold:
        pass
    initial=[]
    for data in tables:
        if schema is None:
            initial.append(None)
            continue
        check,rows=normalize(table(data))
        assert schema==check
        initial.append(compact(first_answer(proposal,rows)) if proposal else None)
    audit=corrected.get("audit",{})
    refuted=bool(audit.get("counterexample")) and not corrected.get("reading")
    outputs=dict(previous=previous,prior=prior,proposal=initial,
                 witness_only=answers if refuted else initial,
                 reject=initial if audit.get("decision")=="consistent" and not corrected.get("reading") else [None]*64,
                 offline=local,corrected=answers)
    record=dict(name=name,request=q,source=source,profile=profile,datasets=digest(tables),calls=model.calls,
                proposal=proposal,policy=corrected,offline=digest(offline),offline_reason=offline.get("reason"),
                outputs={k:digest(v) for k,v in outputs.items()})
    return record,outputs,{"model_us":latency,"local_us":timing}


def run(panel_data,expected=None):
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        values=old_runs(home/"old",panel_data)
        prior=prior_runs(home/"prior",panel_data)
        work=home/"new"
        work.mkdir()
        archive(work,ROOT/"zero-dist"/"1.7"/"AX-ZERO.zip",NEW)
        from axi import zero_work,zero_work_learn,zero_work_read,zero_work_model,zero_work_schema,zero_work_batch,zero_work_plan,zero_work_prose
        from axi.task import digest
        for m in (zero_work,zero_work_learn,zero_work_read,zero_work_model,zero_work_schema,zero_work_batch,zero_work_plan,zero_work_prose):
            assert str(work/"AX-ZERO.pyz") in m.__file__
        if expected is not None:
            assert [x[0] for x in panel_data]==[v["name"] for v in expected]
        records=[]
        outputs={}
        with (runtime(home) if expected is None else nullcontext()):
            for i,(name,q,source,fields) in enumerate(panel_data):
                model=Caller(3) if expected is None else Replay(expected[i]["calls"])
                rec,out,us=predict(name,q,source,fields,values[name],prior[name],model)
                if expected is None:
                    emit("prediction",result=rec,**us)
                else:
                    assert digest(expected[i])==digest(rec),name
                records.append(rec)
                outputs[name]=out
        return records,outputs


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--replay",type=Path)
    parser.add_argument("--words",type=Path)
    args=parser.parse_args()
    assert __debug__
    if not args.replay:
        assert os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    panel_data=list(written(args.words)) if args.words else list(tasks())
    emit("env",os=sys.platform,python=platform.python_version(),cpu=os.cpu_count(),threads=4,gpu="NOT_RUN",
         old=OLD,prior=PRIOR,new=NEW,model=SHA if not args.replay else "REPLAY",tasks=len(panel_data))
    expected=from_report(args.replay) if args.replay else None
    records,out=run(panel_data,expected)
    from axi.task import canonical,digest
    if expected is not None:
        emit("work_replay",sha=digest(records),count=len(records),os=sys.platform)
        return
    raw=canonical(records).encode()
    target=Path(os.environ["RUNNER_TEMP"])/"axi-r070.json"
    with target.open("xb") as f:
        f.write(raw)
    assert hashlib.sha256(raw).hexdigest()==digest(records)
    emit("frozen",sha=digest(records),count=len(records),os=sys.platform,calls=sum(len(r["calls"]) for r in records))
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as gate:
        gate.write("fingerprint="+digest(records)+"\n")


if __name__=="__main__":
    main()

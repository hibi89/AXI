"""Blind policy, ordering and one-to-one matching predictions from pinned customer copies and one CPU model proposal."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"ci"))
from tempfile import TemporaryDirectory
from contextlib import nullcontext
from time import perf_counter_ns
import json,os
from speed_r042 import archive
from speed_r008 import runtime,emit,SHA
from zero_work_caller import Caller
from speed_r055 import Replay
from order_questions_r070 import ITEMS,FRAGMENTS
import re,argparse

PRIOR="2a9b1e56699079ffe0728a7fc5975086a0e18503a87f0d276b3edf778b0cb337"
NEW="45fd218c2bf3940e8083535b38beb811e93e00a32b7949f17f45fa634359e245"


def bundle(directory,version,sha):
    directory.mkdir()
    archive(directory,ROOT/"zero-dist"/version/"AX-ZERO.zip",sha)
    from axi import zero_work
    assert str(directory/"AX-ZERO.pyz") in zero_work.__file__
    return zero_work


def panel(words=None):
    if not words:
        return ITEMS
    from axi.task import digest
    rows=[json.loads(line) for line in Path(words).read_bytes().splitlines()]
    records=[{k:v for k,v in r.items() if k!="case"} for r in rows if r["case"]=="paraphrase"]
    assert [z["sha"] for z in rows if z["case"]=="frozen"]==[digest(records)]
    result=[]
    for (name,kind,q),rec in zip(FRAGMENTS,records,strict=True):
        assert rec["name"]==name and rec["source"]==[kind,q]
        assert rec["text"]==rec["call"]["reply"].get("text","")
        result.append((name,kind,rec["text"]))
    return result


def run(previous=None,words=None,resume=None):
    requests=panel(words)
    partial=[]
    if resume:
        assert previous is None
        partial=[x for x in map(json.loads,Path(resume).read_bytes().splitlines())
                 if x["case"]=="assignment_prediction"]
        assert 0<len(partial)<len(requests)
        assert [r["result"]["name"] for r in partial]==[r[0] for r in requests[:len(partial)]]
    if previous is None:
        assert os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        prior=bundle(home/"old","1.6",PRIOR)
        old=[prior.answer(q) for _,_,q in requests]
        current=bundle(home/"new","1.7",NEW)
        from axi.zero_order import prompt
        from axi.zero_match import prompt as pairs
        from axi.zero_policy import prompt as policy
        from axi.task import digest,canonical
        records=[]
        with (runtime(home) if previous is None else nullcontext()):
            for i,(name,kind,q) in enumerate(requests):
                reuse=partial[i] if i<len(partial) else None
                model=(Replay([previous[i]["call"]]) if previous is not None else
                       Replay([reuse["result"]["call"]]) if reuse else Caller(1))
                local_start=perf_counter_ns()
                offline=current.answer(q)
                local_us=round((perf_counter_ns()-local_start)/1000)
                # Give the single-call baseline the correct family even for questions
                # the client could not read. Never give the application a family hint.
                clean=" ".join(re.sub(r"\s*[\r\n]+\s*",". ",q.strip()).split())
                if offline.get("kind")==kind and "question" in offline:
                    clean=offline["question"]
                msg={"match":pairs,"order":prompt,"policy":policy}[kind](clean)
                draft=model.generate(msg)
                call=model.calls[0]
                assert digest(call["reply"])==call["output"] and digest(msg)==call["prompt"]
                start=perf_counter_ns()
                checked=current.answer(q,draft=draft)
                compute_us=round((perf_counter_ns()-start)/1000)
                for result,used in [(checked,draft),(offline,None)]:
                    if result.get("audit"):
                        assert current.verify(q,None,result,draft=used),name
                replay=Replay([call])
                if checked.get("kind")==kind:
                    live=current.answer(q,model=replay)
                    if replay.calls:
                        assert live["model"]=="received" and dict(live,model="off")==checked
                    else:
                        assert checked==live==offline
                else:
                    # No answer on an unrecognized request. Do not use a
                    # call intended for one domain as a different domain's model.
                    assert checked==offline and checked["status"]=="HOLD"
                rec=dict(name=name,q=q,kind=kind,prior=old[i],call=call,offline=offline,checked=checked,
                         model_requested=bool(replay.calls))
                if reuse:
                    assert digest(rec)==digest(reuse["result"])
                    local_us,compute_us=reuse["local_us"],reuse["compute_us"]
                if previous is None:
                    emit("assignment_prediction",result=rec,local_us=local_us,compute_us=compute_us)
                else:
                    assert digest(rec)==digest(previous[i]),name
                records.append(rec)
        if previous is None:
            target=Path(os.environ["RUNNER_TEMP"])/"axi-r070-order.json"
            with target.open("xb") as f:
                f.write(canonical(records).encode())
            emit("frozen",sha=digest(records),count=len(records),os=sys.platform,calls=len(records),reused=len(partial))
        else:
            assert digest(records)==digest(previous)
            emit("order_replay",sha=digest(records),count=len(records),os=sys.platform)
        return records


if __name__=="__main__":
    assert __debug__
    emit("env",os=sys.platform,prior=PRIOR,new=NEW,model=SHA,cpu=os.cpu_count(),threads=4,gpu="NOT_RUN")
    parser=argparse.ArgumentParser()
    parser.add_argument("--words",type=Path)
    parser.add_argument("--resume",type=Path)
    args=parser.parse_args()
    run(words=args.words,resume=args.resume)

"""Blind order predictions from pinned customer copies and one CPU model proposal."""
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
from order_questions_r062 import ITEMS

PRIOR="7b6bd84cb8f5463d5f258e68d03fc00505e5760c8ce68e284853db51993df354"
NEW="b1a2cac4c0260eba724fb23a32d317d524487edd94989acc5b5f283e975bc4c6"


def bundle(directory,version,sha):
    directory.mkdir()
    archive(directory,ROOT/"zero-dist"/version/"AX-ZERO.zip",sha)
    from axi import zero_work
    assert str(directory/"AX-ZERO.pyz") in zero_work.__file__
    return zero_work


def run(previous=None):
    assert len(ITEMS)==len(set(x[0] for x in ITEMS))==len(set(x[1] for x in ITEMS))==28
    if previous is None:
        assert os.environ["RUNNER_ENVIRONMENT"]=="github-hosted"
    with TemporaryDirectory() as tmp:
        home=Path(tmp)
        prior=bundle(home/"old","1.4",PRIOR)
        old=[prior.answer(q) for _,q in ITEMS]
        current=bundle(home/"new","1.5",NEW)
        from axi.zero_order import prompt
        from axi.task import digest,canonical
        records=[]
        with (runtime(home) if previous is None else nullcontext()):
            for i,(name,q) in enumerate(ITEMS):
                model=Caller(1) if previous is None else Replay([previous[i]["call"]])
                msg=prompt(q)
                draft=model.generate(msg)
                call=model.calls[0]
                assert digest(call["reply"])==call["output"] and digest(msg)==call["prompt"]
                local_start=perf_counter_ns()
                offline=current.answer(q)
                local_us=round((perf_counter_ns()-local_start)/1000)
                start=perf_counter_ns()
                checked=current.answer(q,draft=draft)
                compute_us=round((perf_counter_ns()-start)/1000)
                for result,used in [(checked,draft),(offline,None)]:
                    if result.get("audit"):
                        assert current.verify(q,None,result,draft=used),name
                replay=Replay([call])
                live=current.answer(q,model=replay)
                if replay.calls:
                    assert live["model"]=="received" and dict(live,model="off")==checked
                else:
                    assert checked==live==offline
                rec=dict(name=name,q=q,prior=old[i],call=call,offline=offline,checked=checked,
                         model_requested=bool(replay.calls))
                if previous is None:
                    emit("order_prediction",result=rec,local_us=local_us,compute_us=compute_us)
                else:
                    assert digest(rec)==digest(previous[i]),name
                records.append(rec)
        if previous is None:
            target=Path(os.environ["RUNNER_TEMP"])/"axi-r062-order.json"
            with target.open("xb") as f:
                f.write(canonical(records).encode())
            emit("frozen",sha=digest(records),count=len(records),os=sys.platform,calls=len(records))
        else:
            assert digest(records)==digest(previous)
            emit("order_replay",sha=digest(records),count=len(records),os=sys.platform)
        return records


if __name__=="__main__":
    assert __debug__
    emit("env",os=sys.platform,prior=PRIOR,new=NEW,model=SHA,cpu=os.cpu_count(),threads=4,gpu="NOT_RUN")
    run()

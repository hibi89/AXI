"""R009: registered plan vs local model, end-to-end, with a deterministic control."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from speed_r008 import Model, task, runtime, emit, ms, monotonic
from axi.__main__ import submit, solve, execute, automatic
from axi.storage import report
from axi.registry import extract, verify, change
from axi.zero_settlement import run
from axi.task import parse, digest
from axi.evaluate import grade
from contextlib import chdir
from tempfile import TemporaryDirectory
import itertools, os, shutil
from unittest.mock import patch

ARMS=("always","zero","rules")
ORDERS=list(itertools.permutations(ARMS))
CASES=(0,1,2,3,8,9,102,103,104,105,106,107)


def specimen(i):
    obj=task(i)
    if i>=102:
        obj["case"]["rows"].append(dict(vendor="C",receipt="new",cents=500+i))
    return obj


def measure(phase,arm,i):
    start=monotonic()
    spec=specimen(i)
    job=submit(spec)
    m=Model()
    if arm=="zero":
        result=run(job,m)
    elif arm=="rules":
        result=automatic(job)
    else:
        try:
            result=execute(job,lambda obj:solve(obj,m,run_id=job),m)
        except ValueError as err:
            if not m.history or str(err)!="incompatible plan":
                raise
            result=report(job)
    event=result["events"][-1]
    file=Path(".axi/workspaces")/job/"result.json"
    hit=phase=="both" or (phase=="half" and i%2==1)
    expected="L1" if arm=="rules" else "L2" if arm=="zero" and hit else "L3"
    assert len(m.history)==int(expected=="L3")
    ok="artifact" in event["detail"]
    if ok:
        artifact=parse(file.read_bytes())
        output=digest(artifact)
        assert grade(spec["case"],artifact)["correct"]
        assert output==event["detail"]["artifact"]
        assert event["state"]==("HOLD" if artifact["status"]=="HOLD" else "COMPLETED")
        metrics=result["events"][-2]["detail"]
        assert metrics["route"]==expected and metrics["model_calls"]==len(m.history)
        if expected=="L2":
            assert metrics["node"]=="settlement."+spec["case"]["identity"]
    else:
        assert not file.exists() and expected=="L3"
        assert event["state"]==("HOLD" if arm=="zero" else "FAILED")
        output=None
    elapsed=ms(start)
    emit("trial",phase=phase,arm=arm,i=i,route=expected,calls=len(m.history),
         state=event["state"],ok=ok,output=output,total=elapsed,usage=m.history)


def seed(i):
    t=monotonic()
    job=submit(task(i))
    assert automatic(job)["events"][-1]["state"]=="COMPLETED"
    body=extract(job)
    args=body["node"],body["version"]
    checks=verify(*args)
    assert checks["state"]=="validated" and all(checks["checks"])
    change(*args,"promote","isolated public fixture only")
    emit("seed",node=args[0],version=args[1],checks=checks["checks"],ms=ms(t))
    return args


def held(spec,reason):
    job=submit(spec)
    model=Model()
    event=run(job,model)["events"][-1]
    assert event["state"]=="HOLD" and not model.history
    assert event["detail"]["reason"]==reason and "artifact" not in event["detail"]
    emit("control",reason=reason)


def controls():
    assert run(submit(task(0)))["events"][-1]["detail"]["reason"]=="model_unavailable"
    denied=task(0)
    denied["approved_capabilities"]=[]
    held(denied,"missing_write_grant")
    class Wrong:
        def __init__(self):
            self.history=[]
        def generate(self,prompt):
            self.history.append({"fixture":True})
            return dict(key=["receipt"],duplicate="once",conflict="hold")
    event=run(submit(task(1)),Wrong())["events"][-1]
    assert event["state"]=="HOLD" and event["detail"]["reason"]=="model_unavailable_or_plan_rejected"
    assert "artifact" not in event["detail"]
    emit("control",reason="missing_model_and_wrong_key")


def main():
    assert __debug__
    with TemporaryDirectory() as tmp,chdir(tmp):
        emit("env",os=sys.platform,cpu=os.cpu_count(),python=sys.version.split()[0],
             free_mb=shutil.disk_usage(tmp).free//1048576,gpu="NOT_RUN")
        controls()
        with runtime(Path(tmp)):
            warm=Model()
            solve(task(100),warm)
            emit("warmup",usage=warm.history)
            for p,phase in enumerate(("none","half","both")):
                if phase=="half":
                    vendor=seed(201)
                if phase=="both":
                    receipt=seed(200)
                for j,i in enumerate(CASES):
                    for arm in ORDERS[(j+2*p)%6]:
                        measure(phase,arm,i)
        # Server is gone. Confirm that reuse survives and revocation stops output.
        for i in (104,105,106,107):
            job=submit(specimen(i))
            result=run(job)
            assert result["events"][-2]["detail"]["route"]=="L2"
            artifact=parse((Path(".axi/workspaces")/job/"result.json").read_bytes())
            assert grade(specimen(i)["case"],artifact)["correct"]
        other=task(0)
        other["output_schema"]["path"]="other.json"
        other["constraints"]["allowed_paths"]=["other.json"]
        held(other,"experience_or_contract_invalid")
        from axi.backend import apply
        def revoke(case,plan):
            change(*vendor,"revoke","withdraw before publish")
            return apply(case,plan)
        job=submit(task(1))
        with patch("axi.zero_settlement.apply",revoke):
            try:
                run(job)
            except PermissionError:
                pass
        last=report(job)["events"][-1]
        assert last["state"]=="HOLD" and "artifact" not in last["detail"]
        assert not (Path(".axi/workspaces")/job/"result.json").exists()
        held(task(1),"no_eligible_version")
        emit("complete",trials=108,offline=4,revoked_before_output=True)


if __name__=="__main__":
    main()

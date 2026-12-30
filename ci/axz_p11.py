"""Disposable A -> observations -> verified node -> reviewed B -> recovery."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import contextlib
import json
import os
import sys
import project_a as project
from axz_p04 import train
from axz_p05 import constrain
from axz_p06 import MAPPING
from axz_p07 import prepare, attempt
from axz_p09 import resume, find
from demo_a import snapshot, public_mission, ROOT
from axi import registry, node, storage
from axi.__main__ import automatic
from axi.lesson_bridge import infer_identity
from axi.task import digest, parse


def learn(folder, probes, declared, label):
    before = project.snapshot(folder)
    observations = []
    for rows in probes:
        status,total,count = project.trial(folder,rows)
        observations.append(dict(rows=[dict(vendor=v,receipt=r,cents=c) for v,r,c in rows],
                                  observed=dict(status=status,total_cents=total,count=count)))
    assert project.snapshot(folder)==before
    draft = infer_identity(observations)
    if constrain(draft,declared)!="DRAFT":
        return None
    seed = next(x for x in observations if x["observed"]["status"]=="OK")
    task = parse((ROOT/"fixtures/settlement.json").read_bytes())
    task["task_id"] = "observed-"+label
    task["case"].update(identity=draft["identity"],rows=seed["rows"])
    rid = storage.submit(task)
    assert automatic(rid)["events"][-1]["state"]=="COMPLETED"
    assert parse(Path(".axi/workspaces",rid,"out/result.json").read_bytes())==seed["observed"]
    key = registry.extract(rid)["node"]
    assert registry.verify(key,1)["state"]=="validated"
    registry.change(key,1,"promote","synthetic")
    path = Path(node.write_package(key,1)["file"])
    return path,dict(observations=draft["evidence"],source=project.hashes(before),
                     identity=declared,node=key,version=1)


def bundle(task):
    spec = deepcopy(task)
    raw = [dict(ref=r["receipt"],shop=r["vendor"],minor=r["cents"])
           for r in spec["case"].pop("rows")]
    return dict(source="B/input.json",raw=raw,task=spec,contract=dict(
                identity=spec["case"]["identity"],mapping=MAPPING,unit="cents",revision=1))


def exercise(tasks):
    original = Path("A")
    original.mkdir()
    for name,text in project.BASE.items():
        project.put(original/name,text)
    base = project.snapshot(original)
    edits = project.propose(base)
    assert project.preview(base,edits)==project.TARGET
    assert project.snapshot(original)==base and not Path(".axi").exists()
    work = Path.cwd()/"source"
    work.mkdir()
    for k,v in base.items():
        project.put(work/k,v)
    probes = train()
    assert learn(work,probes,"vendor_receipt","reject") is None
    assert not Path(".axi").exists()
    old = learn(work,probes,"receipt","before")
    project.apply(work,project.approval(work))
    new = learn(work,probes,"vendor_receipt","after")
    assert old and new and old[0].name==new[0].name
    files = [new[0],old[0]]
    lessons = [new[1],old[1]]
    output = {}
    for i,task in enumerate(tasks):
        current = bundle(task)
        ticket,_,choice = prepare(current,files)
        assert lessons[choice["index"]]["identity"] == current["contract"]["identity"]
        if i in (0,1,2):
            before = snapshot()
            assert attempt(current,files,None,False)==("HOLD",None)
            stale = deepcopy(current)
            stale["contract"]["revision"] += 1
            assert attempt(stale,files,ticket,False)==("HOLD",None)
            assert snapshot()==before
        status,value = attempt(current,files,ticket,False)
        assert status=="RAN"
        output[task["task_id"]] = value
    assert resume(Path.cwd())=="STAGED" and resume(Path.cwd())=="EXISTING"
    copies = find(Path.cwd())
    assert len(copies)==1 and project.snapshot(copies[0])==base
    assert project.snapshot(work)==project.TARGET and project.snapshot(original)==base
    return output,lessons


def run():
    tasks,oracle = public_mission.cases()
    with TemporaryDirectory() as tmp, contextlib.chdir(tmp):
        values,lessons = exercise(tasks)
        assert len(values)==24 and values==oracle
        print("LAB_RESULT "+json.dumps(dict(method="end_to_end",tested=len(values),
             missed=0,held=sum(x["status"]=="HOLD" for x in values.values()),
             output=digest(values),lessons=lessons,cancel_or_change=6,
             recovery="STAGED_REUSED",original="UNCHANGED"),sort_keys=True))

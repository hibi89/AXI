"""Check a frozen preview against the exact snapshot handed to AXNODE."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import contextlib
import json
from axz_p06 import MAPPING, establish
from demo_a import public_mission, snapshot
from axi import node, storage
from axi.lesson_bridge import adapt_json
from axi.preview import plan
from axi.task import digest, parse


def prepare(bundle, files):
    # Copy through canonical values so caller mutations cannot affect our work item.
    current = parse(json.dumps(bundle, ensure_ascii=False).encode())
    contract = current["contract"]
    spec = current["task"]
    spec["case"]["rows"] = adapt_json(current["raw"], contract["mapping"])
    if spec["case"]["identity"] != contract["identity"]:
        return None
    preview = plan(spec, files)
    if preview["decision"] != "READY":
        return None
    selected = preview["selected"]
    ticket = digest(dict(source=current["source"],contract=contract,raw=current["raw"],
                         task=spec,selection=selected["binding"]))
    return ticket, spec, selected


def attempt(bundle, files, reviewed, after_copy):
    candidate = prepare(bundle,files)
    if not candidate or reviewed != candidate[0]:
        return "HOLD",None
    _,spec,choice = candidate
    if after_copy:
        bundle["raw"][0]["minor"] += 999
    rid = storage.submit(spec)
    result = node.operate(SimpleNamespace(op="run", file=files[choice["index"]],
                          expect_preview=choice["binding"], run_id=rid))
    assert result["events"][-2]["detail"]["route"] == "AXNODE"
    return "RAN",parse(Path(".axi/workspaces",rid,"out/result.json").read_bytes())


def check(tasks,oracle):
    files = establish(tasks)
    for key in ("D02-raw","D03-raw"):
        task = tasks[key]
        raw = [dict(ref=r["receipt"],shop=r["vendor"],minor=r["cents"]) for r in task["case"]["rows"]]
        base = dict(source="B/input.json",task=task,raw=raw,contract=dict(
                    identity=task["case"]["identity"],revision=1,mapping=MAPPING,unit="cents"))
        reviewed,_,selected = prepare(base,files)
        records = {}
        for case in ("clean","after_copy","mapping","revision","unit","source","amount","task_id","no_review","key_order"):
            changed = deepcopy(base)
            if case == "mapping":
                changed["contract"]["mapping"].update(receipt="shop",vendor="ref")
            elif case == "revision":
                changed["contract"]["revision"] += 1
            elif case == "unit":
                changed["contract"]["unit"] = "dollars"
            elif case == "source":
                changed["source"] = "C/input.json"
            elif case == "amount":
                changed["raw"][0]["minor"] += 100
            elif case == "task_id":
                changed["task"]["task_id"] = "new-id"
            elif case == "key_order":
                changed["raw"] = [dict(reversed(list(r.items()))) for r in raw]
            baseline = prepare(changed,files)
            same = baseline is not None and baseline[2]["binding"] == selected["binding"]
            initial = snapshot()
            status,value = attempt(changed,files,None if case=="no_review" else reviewed,case=="after_copy")
            if case in ("clean","after_copy","key_order"):
                assert status == "RAN" and value == oracle[key]
            else:
                assert status == "HOLD" and initial == snapshot()
            records[case] = dict(same_binding=same,status=status,value=value)
        print("LAB_RESULT "+json.dumps(dict(method=key,tested=len(records),missed=0,
                                             cases=records),sort_keys=True))


def run():
    tasks,oracle = public_mission.cases()
    with TemporaryDirectory() as tmp, contextlib.chdir(tmp):
        check({t["task_id"]:t for t in tasks},oracle)

"""Cross-project reuse: validate a reviewed semantic mapping before preview."""
import contextlib
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from axi import node, registry, storage
from axi.__main__ import automatic
from axi.lesson_bridge import adapt_json
from axi.preview import plan
from axi.task import digest
from demo_a import public_mission

MAPPING = dict(receipt="ref", vendor="shop", cents="minor")


def bind(review, current, requested):
    # The trusted digest comes from the test harness, never from a lesson.
    if review is None:
        return "CHOOSE"
    if digest(current) != review or current["identity"] != requested:
        return "HOLD"
    return "READY"


def establish(tasks):
    files = []
    for key in ("D02-raw","D03-raw"):
        rid = storage.submit(tasks[key])
        assert automatic(rid)["events"][-1]["state"] == "COMPLETED"
        item = registry.extract(rid)["node"]
        assert registry.verify(item,1)["state"] == "validated"
        registry.change(item,1,"promote","synthetic")
        files.append(Path(node.write_package(item,1)["file"]))
    return files


def check(tasks, oracle):
    files = establish(tasks)
    stats = {}
    for key in ("D02-raw","D03-raw"):
        source = tasks[key]
        identity = source["case"]["identity"]
        raw = [dict(ref=r["receipt"],shop=r["vendor"],minor=r["cents"])
               for r in source["case"]["rows"]]
        trusted = dict(project="B", revision=2, identity=identity,
                       mapping=MAPPING, unit="cents", conflict="hold")
        for variant in ("clean","reordered","swap","stale","unit","foreign","policy","unknown"):
            current = copy.deepcopy(trusted)
            review = digest(trusted)
            if variant == "swap":
                current["mapping"].update(receipt="shop",vendor="ref")
            elif variant == "stale":
                current["revision"] -= 1
            elif variant == "unit":
                current["unit"] = "dollars"
            elif variant == "foreign":
                current["project"] = "A"
            elif variant == "policy":
                current["identity"] = "vendor_receipt" if identity=="receipt" else "receipt"
            elif variant == "unknown":
                review = None
            elif variant == "reordered":
                current["mapping"] = dict(reversed(list(MAPPING.items())))
            rows = adapt_json(raw,current["mapping"])
            spec = dict(source,case=dict(source["case"],rows=rows,identity=current["identity"]))
            baseline = plan(spec,files)
            status = bind(review,current,identity)
            expected = "READY" if variant in ("clean","reordered") else (
                       "CHOOSE" if variant == "unknown" else "HOLD")
            assert status == expected
            record = dict(before=baseline["decision"],after=status)
            if status == "READY":
                selected = baseline["selected"]
                assert baseline["decision"] == "READY" and selected["identity"] == identity
                rid = storage.submit(spec)
                events = node.operate(SimpleNamespace(op="run",file=files[selected["index"]],
                                      expect_preview=selected["binding"],run_id=rid))["events"]
                detail = events[-2]["detail"]
                assert detail["model_calls"] == 0 and detail["route"] == "AXNODE"
                value = json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())
                assert value == oracle[key]
                record["result"] = value
            stats[key+"/"+variant] = record
    print("LAB_RESULT "+json.dumps(dict(method="reviewed_context",tested=len(stats),
          missed=sum(r["after"]=="READY" and k.split("/")[1] not in ("clean","reordered") for k,r in stats.items()),
          results=stats),sort_keys=True))


def run():
    tasks,oracle = public_mission.cases()
    with TemporaryDirectory() as tmp, contextlib.chdir(tmp):
        check({t["task_id"]:t for t in tasks},oracle)

"""Paired end-to-end costs, isolated ledgers, balanced order, no model."""
import contextlib
import json
import os
from pathlib import Path
import statistics
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns as clock
from types import SimpleNamespace
from axz_p06 import establish
from demo_a import public_mission
from axi import node, storage, model
from axi.__main__ import automatic
from axi.preview import plan
from axi.task import digest


def measure(mode, tasks, oracle):
    with TemporaryDirectory() as tmp, contextlib.chdir(tmp):
        start = clock()
        if mode != "L1":
            files = establish({t["task_id"]:t for t in tasks})
        prep = clock()-start
        samples = []
        outputs = []
        for spec in tasks:
            start = clock()
            if mode == "preview":
                chosen = plan(spec,files)["selected"]
                path = files[chosen["index"]]
                binding = chosen["binding"]
            elif mode == "known":
                path = files[int(spec["case"]["identity"]=="vendor_receipt")]
                binding = None
            rid = storage.submit(spec)
            trace = (automatic(rid) if mode=="L1" else node.operate(
                SimpleNamespace(op="run",file=path,run_id=rid,expect_preview=binding)))["events"]
            output = json.loads(Path(".axi/workspaces",rid,"out/result.json").read_bytes())
            samples.append(clock()-start)
            detail = trace[-2]["detail"]
            assert detail["route"] == ("L1" if mode=="L1" else "AXNODE")
            assert detail["model_calls"] == 0 and output==oracle[spec["task_id"]]
            assert trace[0]["detail"]["task_digest"] == digest(spec)
            outputs.append([spec["task_id"],output,trace[-1]["state"]])
        return dict(prep_ns=prep,ns=samples,total_ns=prep+sum(samples),result=digest(sorted(outputs)))


def run():
    def guard(event,args):
        if event.startswith("socket.") or event in ("subprocess.Popen","os.system"):
            os._exit(98)
    sys.addaudithook(guard)
    model.Ollama.generate = lambda *args,**kwargs: os._exit(97)
    tasks,oracle = public_mission.cases()
    assert len(tasks)==24
    modes = ["L1","known","preview"]
    results = {mode:[] for mode in modes}
    for i in range(6):
        order = modes[i%3:] + modes[:i%3]
        for mode in (order if i<3 else order[::-1]):
            results[mode].append(measure(mode,tasks if i%2==0 else tasks[::-1],oracle))
    assert len({s["result"] for samples in results.values() for s in samples})==1
    for mode,rows in results.items():
        print("LAB_RESULT "+json.dumps(dict(method=mode,tested=144,missed=0,
             median_ms=round(statistics.median(s["total_ns"] for s in rows)/1e6,2),
             warm_ms=round(statistics.median(sum(s["ns"]) for s in rows)/1e6,2),
             trials=rows),sort_keys=True))

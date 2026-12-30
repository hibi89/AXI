"""Production exporter sizes, equivalent inspection, and approval separation."""
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from statistics import median
from time import perf_counter_ns
import json
from axz_p06 import establish
from axz_p41 import install
from axz_p43 import ROOT
from axz_p55 import whole
from axz_p56 import buffered
from axi import node,registry
from axi.task import parse
from public_mission import cases


def run():
    tasks,_ = cases()
    with TemporaryDirectory() as tmp,chdir(tmp):
        paths = establish({t["task_id"]:t for t in tasks})
        key,ver = install()
        paths.append(Path(node.write_package(key,ver)["file"]))
        for i,path in enumerate(paths):
            component = "expression" if i==2 else "rules"
            meta = parse(Path(str(path)+".axi.json").read_bytes())
            valid = node.preflight(path)
            assert valid["status"]=="MATCH",valid
            expected = whole(path,component,3)
            assert expected[0]==meta["binary_sha256"]
            timings = {"whole":[],"buffered":[]}
            for trial in range(10):
                order = (whole,buffered) if trial%2==0 else (buffered,whole)
                for fn in order:
                    start = perf_counter_ns()
                    for _ in range(30):
                        assert fn(path,component,3)==expected
                    timings[fn.__name__].append((perf_counter_ns()-start)//30000)
            registry.change(meta["node"],meta["version"],"revoke","synthetic")
            assert whole(path,component,3)==buffered(path,component,3)==expected
            revoked = node.preflight(path)
            assert revoked["status"]=="HOLD" and revoked["execution"]=="NOT_RUN"
            print("LAB_RESULT "+json.dumps(dict(method="package_"+str(i),tested=600,missed=0,
                  bytes=path.stat().st_size,selected=len(expected[1]),revoked=revoked["reason"],
                  median_us={k:median(v) for k,v in timings.items()},trials=timings),sort_keys=True))

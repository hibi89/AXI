"""Measure peak Python allocations when reading a selected verified AXNODE sector."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from statistics import median
import gc
import hashlib
import json
import tracemalloc
from axi import node
from axi.task import require


def whole(path,key,kind):
    raw = node.bounded(path,node.MAX_SIZE)
    package = node.Container(raw)
    identity = package.verify()
    return identity,package.load(key,kind),len(raw)


def select(path,key,kind):
    with node._checked_reader(path,node.HEADER.size,node.MAX_SIZE) as (source,size):
        header = node._read_exact(source,node.HEADER.size)
        layout = node._layout(header,size)
        source.seek(layout[1])
        index = node._read_exact(source,layout[2])
        entries = node._entries(index,layout,inspection=False)
        entry = entries.get(key)
        require(entry and entry["kind"]==kind,"sector type")
        source.seek(node.HEADER.size)
        full = hashlib.sha256(header)
        kept = bytearray()
        for name,item in sorted(entries.items(),key=lambda pair:pair[1]["offset"]):
            left = item["size"]
            part = hashlib.sha256()
            while left:
                block = node._read_exact(source,min(256*1024,left))
                left -= len(block)
                part.update(block)
                full.update(block)
                if name==key:
                    kept.extend(block)
            require(part.hexdigest()==item["sha256"],"payload hash")
        full.update(index)
    return full.hexdigest(),bytes(kept),size


def profile(fn,path):
    gc.collect()
    tracemalloc.start()
    try:
        start = perf_counter_ns()
        result = fn(path,"rules",3)
        elapsed = (perf_counter_ns()-start)//1000
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return result,[peak,elapsed]


def run():
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"synthetic.axnode"
        for mb in (0,1,8,32):
            sectors = [("control",1,b"{}"),("rules",3,b'{"kind":"review"}')]
            for i in range(mb):
                sectors.append(("aux"+str(i),3,bytes([i%255])*(1<<20)))
            path.write_bytes(node.pack(sectors))
            del sectors
            expected = node.inspect_file(path,verify=True)["envelope_sha256"]
            trials = {"whole":[],"select":[]}
            for i in range(6):
                for fn in ((whole,select) if i%2==0 else (select,whole)):
                    result,measure = profile(fn,path)
                    assert result==(expected,b'{"kind":"review"}',path.stat().st_size)
                    trials[fn.__name__].append(measure)
            if mb:
                with path.open("r+b") as stream:
                    stream.seek(node.HEADER.size+64)
                    byte = stream.read(1)
                    stream.seek(-1,1)
                    stream.write(bytes([byte[0]^1]))
                for fn in (whole,select):
                    try:
                        fn(path,"rules",3)
                    except ValueError as exc:
                        assert str(exc)=="payload hash"
                    else:
                        raise AssertionError("unverified auxiliary data")
            med = {k:[median(x[i] for x in v) for i in (0,1)] for k,v in trials.items()}
            print("LAB_RESULT "+json.dumps(dict(method=str(mb)+"MiB",tested=12,missed=0,
                  bytes_read=path.stat().st_size,median_bytes_us=med,trials=trials),sort_keys=True),flush=True)

"""Vary selected sector size at a fixed total and compare retained buffers."""
import gc
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from statistics import median
from time import perf_counter_ns
import tracemalloc
from axz_p55 import select,whole,node
from axi.task import require


def buffered(path,key,kind):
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
        kept = None
        for name,item in sorted(entries.items(),key=lambda pair:pair[1]["offset"]):
            left = item["size"]
            part = hashlib.sha256()
            while left:
                # The selected immutable bytes are already the result.
                block = node._read_exact(source,left if name==key else min(256*1024,left))
                part.update(block)
                full.update(block)
                left -= len(block)
                if name==key:
                    kept = block
            require(part.hexdigest()==item["sha256"],"payload hash")
        full.update(index)
    return full.hexdigest(),kept,size


def run():
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"matrix.axnode"
        for target,other in [(1,0),(1,7),(4,4),(7,1),(8,0)]:
            parts = [("control",1,b"{}"),("rules",3,b"z"*(target<<20))]
            if other:
                parts.append(("aux",3,b"m"*(other<<20)))
            path.write_bytes(node.pack(parts))
            expected = node.inspect_file(path,verify=True)["envelope_sha256"]
            measures = {fn.__name__:[] for fn in (whole,select,buffered)}
            for i in range(6):
                fns = [whole,select,buffered]
                fns = fns[i%3:]+fns[:i%3]
                for fn in (fns if i<3 else fns[::-1]):
                    gc.collect()
                    tracemalloc.start()
                    start = perf_counter_ns()
                    sha,out,size = fn(path,"rules",3)
                    elapsed = (perf_counter_ns()-start)//1000
                    peak = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
                    assert sha==expected and size==path.stat().st_size and out==parts[1][2]
                    measures[fn.__name__].append([peak,elapsed])
                    del out
            for offset in (node.HEADER.size+2,path.stat().st_size-1):
                raw = path.read_bytes()
                with path.open("r+b") as f:
                    f.seek(offset)
                    f.write(bytes([raw[offset]^1]))
                try:
                    buffered(path,"rules",3)
                except ValueError:
                    pass
                else:
                    raise AssertionError("changed package accepted")
                path.write_bytes(raw)
            stats = {k:[median(t[i] for t in v) for i in (0,1)] for k,v in measures.items()}
            print("LAB_RESULT "+json.dumps(dict(method=f"{target}+{other}",tested=18,missed=0,
                median_bytes_us=stats,trials=measures),sort_keys=True),flush=True)

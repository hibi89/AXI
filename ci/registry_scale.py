"""Measure only the experience list read path, with synthetic metadata, never activating anything."""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
import zipfile

ROOT=Path(__file__).resolve().parents[1]
VERSIONS={"before":("AXI-ebd2a12.zip","82efdd734348220091c6c27d321aa46a657011004448afcc577ab0c6d2bee643"),
          "after":("AXI-f0234d3.zip","31db7584cdb977d318c46920d0251031859fe33f09de08b3f48b7f1b84d41bae")}
QUERIES=["","구간 초안","settlement revoked","node009","no-such-tag"]


def worker(target,n):
    sys.path.insert(0,target)
    from axi import registry as r
    from axi.task import canonical,digest
    assert str(r.__file__).startswith(target)
    with r.registry() as db:
        for i in range(n):
            version=1+i%2
            key=f"node{i//2:03d}"
            body=dict(node=key,version=version,name="backend.axnode")
            if i%4<2:
                body.update(family="backend.settlement",identity="receipt",strategy="split.v1")
            else:
                body.update(family="backend.transform",binding=dict(schema=dict(prices="list",discount="int")),
                            induction=dict(grammar="discount-band.v1",band=[5,22,1]))
            db.execute("INSERT INTO versions VALUES(?,?,?,?)",(key,version,canonical(body),digest(body)))
            for action in (["draft","revoked"] if version==1 else ["draft"]):
                db.execute("INSERT INTO changes(node,version,action,evidence) VALUES(?,?,?,?)",
                           (key,version,action,"{}"))
    original=r.registry
    def state():
        with original() as db:
            return digest([db.execute("SELECT * FROM "+table+" ORDER BY rowid").fetchall()
                           for table in ("versions","changes","active")])
    unchanged=state()
    @contextmanager
    def trace():
        nonlocal statements
        def log(sql):
            nonlocal statements
            if sql.strip().split()[0].upper() in ("SELECT","WITH"):
                statements+=1
        with original() as db:
            db.set_trace_callback(log)
            yield db
    rows=[]
    for q in QUERIES:
        sample=r.discover(q)
        expected=digest(sample)
        count=sample["count"]
        del sample
        statements=0
        r.registry=trace
        assert digest(r.discover(q))==expected
        r.registry=original
        timings=[]
        for _ in range(5):
            start=time.perf_counter_ns()
            result=r.discover(q)
            timings.append((time.perf_counter_ns()-start)/1000000)
            assert digest(result)==expected
            del result
        row=dict(q=q,sha=expected,count=count,sql=statements,ms=timings,mid=statistics.median(timings))
        if not q:
            tracemalloc.start()
            result=r.discover(q)
            row["peak"]=tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            assert digest(result)==expected
            del result
        rows.append(row)
    assert unchanged==state()
    print(json.dumps(rows))


def compare(root):
    programs={}
    for label,(filename,sha) in VERSIONS.items():
        path=ROOT/"packaging"/filename
        assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
        with zipfile.ZipFile(path) as z:
            programs[label]=z.extract("axi.pyz",root/label)
    for n in (24,240,2400):
        results={}
        for label,target in programs.items():
            folder=root/(label+str(n))
            folder.mkdir()
            p=subprocess.run([sys.executable,"-I","-B","-X","utf8",str(Path(__file__).resolve()),target,str(n)],
                             cwd=folder,capture_output=True,timeout=290)
            if p.returncode:
                raise RuntimeError(p.stderr[-1100:])
            results[label]=json.loads(p.stdout)
        x,y=results.values()
        assert [a["sha"] for a in x]==[a["sha"] for a in y]
        assert [a["count"] for a in y]==[n,n//4,n//4,2,0]
        print("SCALE_CASE",json.dumps(dict(size=n,**results)),flush=True)


if __name__=="__main__":
    assert sys.flags.optimize==0
    if len(sys.argv)==3:
        worker(sys.argv[1],int(sys.argv[2]))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            compare(Path(tmp))

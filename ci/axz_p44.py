"""One durable queue ID per verified step. Temporary public data only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import subprocess
import os
import json
import hashlib
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from axi import storage
from axi.task import digest,validate
from axi.__main__ import automatic
from axz_p43 import flow


def once(key,spec):
    validate(spec)
    with storage.ledger() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS lab_steps(slot TEXT PRIMARY KEY,run TEXT UNIQUE NOT NULL)")
        row = db.execute("SELECT run FROM lab_steps WHERE slot=?",(key,)).fetchone()
        if row:
            current,checksum = storage.checked_spec(db,row[0])
            if current!=spec or digest(spec)!=checksum:
                raise ValueError("step changed")
            return row[0]
        rid = storage._enqueue(db,spec)
        db.execute("INSERT INTO lab_steps VALUES (?,?)",(key,rid))
        return rid


def work(cut):
    steps = []
    def runner(spec):
        slot = len(steps)
        rid = once("sample/"+str(slot),spec)
        if cut==slot*2:
            os._exit(83)
        events = storage.report(rid)["events"]
        if events[-1]["state"]=="QUEUED":
            events = automatic(rid)["events"]
        if cut==slot*2+1:
            os._exit(83)
        if events[-1]["state"]!="COMPLETED":
            raise ValueError("unresolved step")
        artifact = Path(".axi/workspaces",rid,"out/result.json")
        if hashlib.sha256(artifact.read_bytes()).hexdigest()!=events[-1]["detail"]["artifact"]:
            raise ValueError("output changed")
        steps.append(rid)
        return rid,events
    trace = []
    assert flow("clean",trace,runner)=="REPORT"
    with storage.ledger() as db:
        assert db.execute("SELECT COUNT(*) FROM tasks").fetchone()==(5,)
        assert db.execute("SELECT COUNT(*) FROM receipts WHERE state='COMPLETED'").fetchone()==(5,)
        assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
    print(json.dumps([steps,digest(trace)]))


def initiate(tmp,point):
    result = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),str(point)],
                            cwd=tmp,timeout=40,capture_output=True)
    assert result.returncode==(83 if point>=0 else 0),result.stderr
    if point<0:
        return json.loads(result.stdout)


def run():
    hashes = set()
    for point in range(10):
        with TemporaryDirectory() as tmp:
            initiate(tmp,point)
            resumed = initiate(tmp,-1)
            repeat = initiate(tmp,-1)
            assert resumed==repeat and len(set(resumed[0]))==5
            hashes.add(resumed[1])
    assert len(hashes)==1
    print("LAB_RESULT "+json.dumps(dict(method="five_step_restart",tested=10,missed=0,
          steps=5,trace=hashes.pop()),sort_keys=True))


if __name__=="__main__" and len(sys.argv)==2:
    work(int(sys.argv[1]))

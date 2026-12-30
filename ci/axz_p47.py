"""Read-only reconciliation of historical receipts and current working files."""
from pathlib import Path
from contextlib import closing
import hashlib
import json
import sqlite3
from tempfile import TemporaryDirectory
from axi.task import canonical,parse,digest
from axz_p45 import launch,deterministic
from axz_p46 import EDIT


def inspect(root):
    folder = root/".axi"
    if not (folder/"store.sqlite").is_file():
        return dict(status="EMPTY",steps=[])
    with closing(sqlite3.connect((folder/"store.sqlite").as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        rows = db.execute("SELECT slot,run FROM lab_steps ORDER BY slot").fetchall()
        steps = []
        for index,(slot,rid) in enumerate(rows):
            if slot!="synthetic/"+str(index) or len(rid)!=32 or any(c not in "0123456789abcdef" for c in rid):
                return dict(status="INVALID",steps=steps)
            raw,checksum = db.execute("SELECT spec,hash FROM tasks WHERE id=?",(rid,)).fetchone()
            task = parse(raw)
            events = db.execute("SELECT state,detail FROM receipts WHERE id=? ORDER BY seq",(rid,)).fetchall()
            if not events or checksum!=digest(task) or parse(events[0][1])["task_digest"]!=checksum:
                return dict(status="INVALID",steps=steps)
            state,detail = events[-1]
            output = folder/"workspaces"/rid/"out/result.json"
            value = digest(deterministic(task)[0])
            if state=="COMPLETED" and parse(detail)["artifact"]!=value:
                status = "RECEIPT_CHANGED"
            elif output.is_symlink():
                status = "UNSUPPORTED_PATH"
            elif not output.exists():
                status = "MISSING" if state=="COMPLETED" else "UNFINISHED"
            elif not output.is_file() or output.stat().st_size>1048576:
                status = "INVALID_OUTPUT"
            elif hashlib.sha256(output.read_bytes()).hexdigest()!=value:
                status = "LATER_EDIT"
            elif state!="COMPLETED":
                status = "UNFINISHED"
            else:
                obj = folder/"objects"/value
                status = "VERIFIED" if obj.is_file() and not obj.is_symlink() and obj.read_bytes()==output.read_bytes() else "OBJECT_CHANGED"
            steps.append(dict(family=task["family"],historical=state,current=status))
            if status!="VERIFIED":
                return dict(status="HOLD",reason=status,steps=steps)
    return dict(status="VERIFIED" if len(steps)==5 else "PARTIAL",steps=steps)


def run():
    outcomes = []
    for slot in range(5):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            launch(root,slot*3+1)
            assert inspect(root)["reason"]=="UNFINISHED"
            partial = root/".axi/workspaces"/find_id(root,slot)/"out/result.json"
            partial.write_bytes(EDIT)
            assert inspect(root)["reason"]=="LATER_EDIT" and partial.read_bytes()==EDIT
            outcomes.append("pending")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        launch(root,0)
        ids,_ = launch(root,-1)
        assert inspect(root)["status"]=="VERIFIED"
        for i,rid in enumerate(ids):
            out = root/".axi/workspaces"/rid/"out/result.json"
            data = out.read_bytes()
            out.write_bytes(EDIT)
            r = inspect(root)
            assert r["reason"]=="LATER_EDIT" and r["steps"][-1]["historical"]=="COMPLETED"
            assert out.read_bytes()==EDIT and len(r["steps"])==i+1
            # Only the test harness resets the disposable fixture for the next case.
            out.write_bytes(data)
            obj = root/".axi/objects"/hashlib.sha256(data).hexdigest()
            obj.write_bytes(EDIT)
            assert inspect(root)["reason"]=="OBJECT_CHANGED" and obj.read_bytes()==EDIT
            obj.write_bytes(data)
            outcomes.extend(["completed","object"])
        assert inspect(root)["status"]=="VERIFIED"
    print("LAB_RESULT "+json.dumps(dict(method="readback",tested=len(outcomes),missed=0,
          verified_controls=2),sort_keys=True))


def find_id(root,slot):
    with closing(sqlite3.connect(root/".axi/store.sqlite")) as db:
        return db.execute("SELECT run FROM lab_steps WHERE slot=?",("synthetic/"+str(slot),)).fetchone()[0]

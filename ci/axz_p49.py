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


from axz_p48 import compare
ORDER = ("research.evidence","qa.python","backend.settlement","workflow.events","frontend.table")


def valid_history(events):
    # Finite transitions for the experiment's deterministic L1 path only.
    allowed = {None:{"QUEUED"},"QUEUED":{"PRECHECK"},"PRECHECK":{"RUNNING"},
               "RUNNING":{"EVALUATING","PRECHECK","FAILED"},
               "EVALUATING":{"COMPLETED","PRECHECK","FAILED","HOLD"}}
    prior = None
    for state,raw in events:
        if state not in allowed.get(prior,set()):
            return False
        detail = parse(raw)
        if type(detail) is not dict:
            return False
        if state=="EVALUATING" and (detail.get("route")!="L1" or detail.get("model_calls")!=0):
            return False
        if state=="COMPLETED" and ("artifact" not in detail or detail.get("path")!="out/result.json"):
            return False
        prior = state
    return True


def inspect(root):
    try:
        return _inspect(root)
    except (sqlite3.Error,KeyError,TypeError,ValueError,RecursionError,OSError,IndexError,SyntaxError):
        return dict(status="INVALID",reason="invalid_record",steps=[])


def _inspect(root):
    folder = root/".axi"
    if not (folder/"store.sqlite").is_file():
        return dict(status="EMPTY",steps=[])
    with closing(sqlite3.connect((folder/"store.sqlite").as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        rows = db.execute("SELECT slot,run FROM lab_steps ORDER BY slot").fetchall()
        steps = []
        if db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]!=len(rows) or len(rows)>len(ORDER):
            return dict(status="INVALID",reason="count",steps=[])
        for index,(slot,rid) in enumerate(rows):
            if slot!="synthetic/"+str(index) or len(rid)!=32 or any(c not in "0123456789abcdef" for c in rid):
                return dict(status="INVALID",steps=steps)
            items = db.execute("SELECT spec,hash FROM tasks WHERE id=?",(rid,)).fetchall()
            if len(items)!=1:
                return dict(status="INVALID",reason="step_link",steps=steps)
            raw,checksum = items[0]
            task = parse(raw)
            events = db.execute("SELECT state,detail FROM receipts WHERE id=? ORDER BY seq",(rid,)).fetchall()
            if not events or checksum!=digest(task) or parse(events[0][1])["task_digest"]!=checksum:
                return dict(status="INVALID",steps=steps)
            if task["family"]!=ORDER[index] or not valid_history(events):
                return dict(status="INVALID",reason="sequence",steps=steps)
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
    cases = compare("checked_history",inspect)
    assert set(cases.values())<={"INVALID","HOLD"}
    for point in (0,1,2):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            launch(root,point)
            assert inspect(root)["status"]=="HOLD"
            launch(root,-1)
            assert inspect(root)["status"]=="VERIFIED"
    print("LAB_RESULT "+json.dumps(dict(method="resume_control",tested=3,missed=0)))

"""Check synthetic ledger shape and ordering, including incomplete histories."""
from pathlib import Path
from contextlib import closing
from tempfile import TemporaryDirectory
import sqlite3
import json
from axz_p45 import launch
from axz_p47 import inspect

MUTATIONS = {
    "swap": ["UPDATE lab_steps SET slot='scratch' WHERE slot='synthetic/0'",
             "UPDATE lab_steps SET slot='synthetic/0' WHERE slot='synthetic/1'",
             "UPDATE lab_steps SET slot='synthetic/1' WHERE slot='scratch'"],
    "gap": ["DELETE FROM lab_steps WHERE slot='synthetic/2'"],
    "tail": ["DELETE FROM lab_steps WHERE slot='synthetic/4'"],
    "orphan": ["UPDATE lab_steps SET run='00000000000000000000000000000000' WHERE slot='synthetic/2'"],
    "unreadable_task": ["UPDATE tasks SET spec='{' WHERE id=?"],
    "bad_start": ["UPDATE receipts SET detail='{}' WHERE id=? AND state='QUEUED'"],
    "bad_finish": ["UPDATE receipts SET detail='{}' WHERE id=? AND state='COMPLETED'"],
    "missing_finish": ["DELETE FROM receipts WHERE id=? AND state='COMPLETED'"],
    "missing_eval": ["DELETE FROM receipts WHERE id=? AND state='EVALUATING'"],
    "missing_start": ["DELETE FROM receipts WHERE id=? AND state='QUEUED'"],
    "bad_history": ["UPDATE receipts SET state='FAILED' WHERE id=? AND state='EVALUATING'"],
    "unreadable_eval": ["UPDATE receipts SET detail='{' WHERE id=? AND state='EVALUATING'"],
    "unknown_step": ["DROP TABLE lab_steps"]
}


def compare(method,reader):
    cases = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        launch(root,0)
        runs,_ = launch(root,-1)
        file = root/".axi/store.sqlite"
        assert reader(root)["status"]=="VERIFIED"
        with closing(sqlite3.connect(":memory:")) as base:
            with closing(sqlite3.connect(file)) as db:
                # Build a minimal synthetic read-model fixture from row values.
                # The source ledger retains all its normal integrity constraints.
                for table,cols in (("lab_steps","slot,run"),("tasks","id,spec,hash"),
                                   ("receipts","seq,id,state,detail")):
                    base.execute(f"CREATE TABLE {table} ({cols})")
                    placeholders = ",".join("?" for _ in cols.split(","))
                    base.executemany(f"INSERT INTO {table} VALUES ({placeholders})",
                                     db.execute(f"SELECT {cols} FROM {table}"))
                base.commit()
            fixture = root/"fixture"
            (fixture/".axi").mkdir(parents=True)
            import shutil
            for folder in ("objects","workspaces"):
                shutil.copytree(root/".axi"/folder,fixture/".axi"/folder)
            file = fixture/".axi/store.sqlite"
            for key,commands in MUTATIONS.items():
                with closing(sqlite3.connect(file)) as db:
                    base.backup(db)
                    with db:
                        for command in commands:
                            db.execute(command,(runs[2],) if "?" in command else ())
                try:
                    result = reader(fixture)
                    cases[key] = result["status"]
                except (sqlite3.Error, ValueError, KeyError, TypeError) as exc:
                    cases[key] = "ERROR_"+type(exc).__name__
            with closing(sqlite3.connect(file)) as db:
                base.backup(db)
        assert reader(fixture)["status"]=="VERIFIED"
        assert reader(root)["status"]=="VERIFIED"
    missed = sum(x=="VERIFIED" or x.startswith("ERROR") for x in cases.values())
    print("LAB_RESULT "+json.dumps(dict(method=method,tested=len(cases),missed=missed,
          cases=cases),sort_keys=True))
    return cases


def run():
    compare("ledger_baseline",inspect)

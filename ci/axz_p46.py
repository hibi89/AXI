"""Preserve later edits on a paused five-domain operation."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import subprocess
import sqlite3
from contextlib import closing
from axz_p45 import launch
import axz_p45

EDIT = b'{"note":"manual revision"}'


def check(slot,when):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        if when=="pending":
            launch(root,slot*3+1)
        else:
            launch(root,slot*3+2)
            launch(root,-1)
        db = root/".axi"/"store.sqlite"
        with closing(sqlite3.connect(db)) as con:
            rid, = con.execute("SELECT run FROM lab_steps WHERE slot=?",("synthetic/"+str(slot),)).fetchone()
            count, = con.execute("SELECT COUNT(*) FROM tasks").fetchone()
        output = root/".axi/workspaces"/rid/"out/result.json"
        assert output.is_file()
        output.write_bytes(EDIT)
        for i in range(2):
            child = subprocess.run([sys.executable,"-I","-B",axz_p45.__file__,"-1"],
                                   cwd=root,capture_output=True,timeout=40)
            assert child.returncode!=0 and output.read_bytes()==EDIT
            with closing(sqlite3.connect(db)) as con:
                actual, = con.execute("SELECT COUNT(*) FROM tasks").fetchone()
                assert actual==count
                status, = con.execute("SELECT state FROM receipts WHERE id=? ORDER BY seq DESC LIMIT 1",(rid,)).fetchone()
                assert status==("FAILED" if when=="pending" else "COMPLETED")
                assert con.execute("PRAGMA integrity_check").fetchone()==("ok",)
        return [slot,when,status]


def run():
    rows = [check(i,w) for i in range(5) for w in ("pending","completed")]
    print("LAB_RESULT "+json.dumps(dict(method="preserved",tested=len(rows),missed=0,
          cases=rows),sort_keys=True))

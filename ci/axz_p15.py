"""Local synthetic SQLite outbox. No writes to the input program or registry."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from contextlib import closing

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"),str(ROOT/"ci")]
from axz_p14 import SOURCE, TARGET, FIELDS, REQUEST, decide, complete


def fixed():
    return dict(project="B",revision=1,source=SOURCE,fields=FIELDS,request=REQUEST)


def initialize(db):
    with closing(sqlite3.connect(db)) as con, con:
        con.execute("CREATE TABLE inbox (id INTEGER PRIMARY KEY, spec TEXT, ticket TEXT, state TEXT)")
        con.execute("CREATE TABLE copies (id INTEGER PRIMARY KEY, content TEXT NOT NULL)")
        spec = fixed()
        con.execute("INSERT INTO inbox VALUES (1,?,?, 'REVIEW')",
                    (json.dumps(spec),decide(spec)["ticket"]))


def submit(db, decision, presented, cut=-1):
    with closing(sqlite3.connect(db,timeout=10,isolation_level=None)) as con:
        con.execute("PRAGMA synchronous=FULL")
        con.execute("BEGIN IMMEDIATE")
        raw,review,state = con.execute("SELECT spec,ticket,state FROM inbox WHERE id=1").fetchone()
        if state!="REVIEW":
            con.rollback()
            return state
        if presented!=review:
            con.rollback()
            return "HOLD"
        if cut==0:
            os._exit(83)
        result = complete(json.loads(raw),decision,presented)
        if result["status"]=="COPY":
            con.execute("INSERT INTO copies VALUES (1,?)",(result["content"],))
        elif result["status"]!="CANCELLED":
            con.rollback()
            return "HOLD"
        if cut==1:
            os._exit(83)
        con.execute("UPDATE inbox SET state=? WHERE id=1",(result["status"],))
        if cut==2:
            os._exit(83)
        con.commit()
        if cut==3:
            os._exit(83)
        return result["status"]


def state(db):
    with closing(sqlite3.connect(db)) as con:
        assert con.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
        row = con.execute("SELECT state FROM inbox").fetchone()[0]
        copies = con.execute("SELECT content FROM copies").fetchall()
        assert copies==([(TARGET,)] if row=="COPY" else [])
        return row


def children(folder,actions,cut,ticket):
    commands = [[sys.executable,"-I","-B",str(Path(__file__).resolve()),action,str(cut),ticket]
                for action in actions]
    workers = [subprocess.Popen(cmd,cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
               for cmd in commands]
    values = []
    for worker in workers:
        raw,error = worker.communicate(timeout=30)
        assert worker.returncode==(83 if cut>=0 else 0),error
        values.append(raw.decode().strip())
    return values


def run():
    ticket = decide(fixed())["ticket"]
    trials = []
    for action in ("approve","cancel"):
        end = "COPY" if action=="approve" else "CANCELLED"
        for point in range(4):
            with TemporaryDirectory() as tmp:
                db = Path(tmp)/"review.sqlite"
                initialize(db)
                children(tmp,[action],point,ticket)
                first = state(db)
                assert first==("REVIEW" if point<3 else end)
                assert submit(db,action,ticket)==end and state(db)==end
                assert submit(db,"cancel" if action=="approve" else "approve",ticket)==end
                assert state(db)==end
                trials.append([action,point,first,end])
    races = []
    for actions in (["approve"]*4, ["cancel"]*4,["approve","cancel"]*2):
        with TemporaryDirectory() as tmp:
            db = Path(tmp)/"review.sqlite"
            initialize(db)
            assert submit(db,"approve","unknown")=="HOLD" and state(db)=="REVIEW"
            values = children(tmp,actions,-1,ticket)
            last = state(db)
            assert last in ("COPY","CANCELLED") and values==[last]*4
            if len(set(actions))==1:
                assert last==("COPY" if actions[0]=="approve" else "CANCELLED")
            races.append(last)
    print("LAB_RESULT "+json.dumps(dict(method="outbox",tested=11,missed=0,
          trials=trials,races=races),sort_keys=True))


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[1] not in ("approve","cancel"):
        raise SystemExit("fixture child only")
    db = Path.cwd()/"review.sqlite"
    if not db.is_file():
        raise SystemExit("missing fixture")
    print(submit(db,sys.argv[1],sys.argv[3],int(sys.argv[2])))

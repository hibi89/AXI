"""Store review events and copies atomically, then replay without caller hints."""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from axz_p15 import fixed
from axz_p16 import create
from axz_p18 import report
from axz_p14 import decide
from axi.task import digest
import json


def start(db):
    view = create(db,fixed())
    with closing(sqlite3.connect(db)) as con,con:
        con.execute("CREATE TABLE IF NOT EXISTS history(job TEXT, seq INTEGER, action TEXT, outcome TEXT, PRIMARY KEY(job,seq))")
        con.execute("CREATE TABLE IF NOT EXISTS heads(job TEXT PRIMARY KEY, n INTEGER)")
        con.execute("INSERT INTO heads VALUES (?,0)",(view["job"],))
    return view


def transition(state,action):
    target = {"approve":"COPY","cancel":"CANCELLED"}[action]
    if state=="REVIEW":
        return target,"COMMITTED"
    return state,"REPEAT" if target==state else "CONFLICT"


def read_state(con,view):
    job = view["job"]
    record = con.execute("SELECT spec,ticket,state,content,n FROM reviews JOIN heads USING(job) WHERE job=?",(job,)).fetchone()
    if record is None:
        return None
    raw,ticket,state,content,n = record
    if raw!=json.dumps(fixed()) or ticket!=view["ticket"]:
        return None
    draft = decide(fixed())
    if (ticket!=digest([job,draft["ticket"]]) or draft["patch"]!=view["patch"] or
            content!=(draft["candidate"] if state=="COPY" else None)):
        return None
    events = con.execute("SELECT seq,action,outcome FROM history WHERE job=? ORDER BY seq",(job,)).fetchall()
    if n!=len(events):
        return None
    actual,conflict = "REVIEW",None
    for number,(seq,action,outcome) in enumerate(events,1):
        if number!=seq or action not in ("approve","cancel"):
            return None
        actual,expected = transition(actual,action)
        if expected!=outcome:
            return None
        if outcome=="CONFLICT":
            conflict = action
    return (actual,conflict,n) if actual==state else None


def record(db,view,action,interrupt=False):
    with closing(sqlite3.connect(db)) as con,con:
        con.execute("BEGIN IMMEDIATE")
        verified = read_state(con,view)
        if verified is None or action not in ("approve","cancel"):
            return "HOLD"
        current,_,n = verified
        state,result = transition(current,action)
        job = view["job"]
        if result=="COMMITTED":
            copy = decide(fixed())["candidate"] if state=="COPY" else None
            con.execute("UPDATE reviews SET state=?,content=? WHERE job=?",(state,copy,job))
        if interrupt:
            raise InterruptedError("injected")
        con.execute("INSERT INTO history VALUES (?,?,?,?)",(job,n+1,action,result))
        con.execute("UPDATE heads SET n=? WHERE job=?",(n+1,job))
        return result


def reopen(db,view):
    # Stable snapshot for page generation, even if a new decision arrives.
    with TemporaryDirectory() as tmp:
        snap = Path(tmp)/"view.sqlite"
        with closing(sqlite3.connect(db)) as src, closing(sqlite3.connect(snap)) as dst:
            src.backup(dst)
            state = read_state(dst,view)
        if state is None:
            return "INVALID","저장된 검토 이력이 일치하지 않습니다."
        return report(snap,view,state[1])


def run():
    with TemporaryDirectory() as tmp:
        db = Path(tmp)/"job.sqlite"
        labels = []
        for first,last in [("approve","cancel"),("cancel","approve")]:
            view = start(db)
            try:
                record(db,view,first,True)
            except InterruptedError:
                pass
            assert reopen(db,view)[0]=="REVIEW"
            assert record(db,view,first)=="COMMITTED"
            assert record(db,view,last)=="CONFLICT"
            assert record(db,view,first)=="REPEAT"
            status,page = reopen(db,view)
            assert ("취소 요청이 도착" in page)==(first=="approve")
            assert status==("COPY" if first=="approve" else "CONFLICT")
            labels.append(status)
            with closing(sqlite3.connect(db)) as con,con:
                con.execute("DELETE FROM history WHERE job=? AND seq=3",(view["job"],))
            assert reopen(db,view)[0]=="INVALID" and record(db,view,first)=="HOLD"
        print("LAB_RESULT "+json.dumps(dict(method="event_replay",tested=2,missed=0,
              labels=labels,rollback=2,broken_tail=2),sort_keys=True))

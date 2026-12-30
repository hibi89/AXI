"""Bind human decisions to one review instance. SQLite contains copies only."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from uuid import uuid4
from axi.task import digest
from axz_p14 import decide, complete
import axz_p15 as old


def create(db,spec):
    view = decide(spec)
    if view["status"]!="REVIEW":
        return view
    job = uuid4().hex
    ticket = digest([job,view["ticket"]])
    with closing(sqlite3.connect(db)) as con,con:
        con.execute("CREATE TABLE IF NOT EXISTS reviews(job TEXT PRIMARY KEY, spec TEXT NOT NULL, ticket TEXT NOT NULL, state TEXT NOT NULL, content TEXT)")
        con.execute("INSERT INTO reviews VALUES (?,?,?,'REVIEW',NULL)",(job,json.dumps(spec),ticket))
    return dict(status="REVIEW",job=job,ticket=ticket,patch=view["patch"])


def resolve(db,job,ticket,action):
    stop = dict(result="HOLD",state=None)
    if type(action) is not str or action not in ("approve","cancel") or type(job) is not str or type(ticket) is not str:
        return stop
    with closing(sqlite3.connect(db,timeout=10)) as con,con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("SELECT spec,ticket,state,content FROM reviews WHERE job=?",(job,)).fetchone()
        if row is None or row[1]!=ticket:
            return stop
        raw,_,state,content = row
        spec = json.loads(raw)
        view = decide(spec)
        if view["status"]!="REVIEW" or digest([job,view["ticket"]])!=ticket:
            return stop
        expected = "COPY" if action=="approve" else "CANCELLED"
        if state!="REVIEW":
            if state not in ("COPY","CANCELLED") or content!=(view["candidate"] if state=="COPY" else None):
                return stop
            return dict(result="REPEAT" if state==expected else "CONFLICT",state=state)
        if content is not None:
            return stop
        result = complete(spec,action,view["ticket"])
        if result["status"]!=expected:
            return stop
        con.execute("UPDATE reviews SET state=?,content=? WHERE job=?",(expected,result.get("content"),job))
        return dict(result="COMMITTED",state=expected)


def run():
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        legacy = base/"old.sqlite"
        old.initialize(legacy)
        ticket = decide(old.fixed())["ticket"]
        assert old.submit(legacy,"approve",ticket)=="COPY"
        another = base/"another.sqlite"
        old.initialize(another)
        assert old.submit(another,"approve",ticket)=="COPY"
        db = base/"reviews.sqlite"
        views = [create(db,old.fixed()) for _ in range(8)]
        assert len({v["ticket"] for v in views})==8
        blocked = 0
        for i,v in enumerate(views):
            action,other = ("approve","cancel") if i%2==0 else ("cancel","approve")
            target = "COPY" if i%2==0 else "CANCELLED"
            for other_view in views:
                if v is not other_view:
                    assert resolve(db,v["job"],other_view["ticket"],action)==dict(result="HOLD",state=None)
                    blocked += 1
            for choice,result in [(action,"COMMITTED"),(action,"REPEAT"),(other,"CONFLICT")]:
                assert resolve(db,v["job"],v["ticket"],choice)==dict(result=result,state=target)
            assert resolve(db,v["job"],ticket,action)==dict(result="HOLD",state=None)
        with closing(sqlite3.connect(db)) as con:
            assert con.execute("SELECT COUNT(*) FROM reviews WHERE content=?",(old.TARGET,)).fetchone()==(4,)
            assert con.execute("SELECT COUNT(*) FROM reviews WHERE content IS NULL AND state='CANCELLED'").fetchone()==(4,)
        print("LAB_RESULT "+json.dumps(dict(method="per_review",tested=blocked,missed=0,
              legacy_replay=True,committed=8,repeats=8,conflicts=8,copies=4),sort_keys=True))

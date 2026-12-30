"""Render the actual persisted review outcome, including unavailable evidence."""
from contextlib import closing
from html import escape
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from axz_p15 import fixed
from axz_p16 import create,resolve
from axz_p17 import check_copy,render,Audit
from axz_p14 import decide
from axi.task import digest

LABELS = {"REVIEW":"검토 대기 중입니다. 사본을 저장하지 않았습니다.",
          "CANCELLED":"검토를 취소했습니다. 저장된 사본이 없습니다.",
          "INVALID":"저장 기록을 확인할 수 없습니다. 사본을 실행하지 않았습니다.",
          "MISSING":"이 검토 건을 찾을 수 없습니다.",
          "CONFLICT":"취소가 먼저 확정되어 승인 요청을 반영하지 않았습니다."}


def report(db,view,action=None):
    with closing(sqlite3.connect(db)) as con:
        row = con.execute("SELECT spec,ticket,state,content FROM reviews WHERE job=?",(view["job"],)).fetchone()
    status = "MISSING" if not row else "INVALID"
    if row:
        raw,ticket,stage,content = row
        try:
            spec = json.loads(raw)
        except (ValueError,TypeError):
            spec = None
        verified = decide(spec)
        if (spec==fixed() and verified["status"]=="REVIEW" and
             digest([view["job"],verified["ticket"]])==ticket==view["ticket"] and
             verified["patch"]==view["patch"]):
            if stage=="COPY" and content==verified["candidate"]:
                evidence = check_copy(db,view)
                html = render(evidence)
                if action!="cancel":
                    html = html.replace("<p>사본 저장 뒤에 취소 요청이 도착했습니다. 이미 저장한 사본은 삭제되지 않았습니다.</p>","")
                return "COPY",html
            if stage in ("REVIEW","CANCELLED") and content is None:
                status = "CONFLICT" if stage=="CANCELLED" and action=="approve" else stage
    return status,("""<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AXI 검토 기록</title><main><h1>AXI · 합성 검토 기록</h1><p>"""
         +escape(LABELS[status])+"</p><code>"+escape(view["job"])+"</code></main></html>")


def run():
    with TemporaryDirectory() as tmp:
        db = Path(tmp)/"reviews.sqlite"
        rows = {}
        def verify(name,v,expected,action=None):
            status,page = report(db,v,action)
            assert status==expected and ("사본 저장 완료" in page)==(expected=="COPY")
            assert ("취소 요청이 도착" in page)==(action=="cancel" and status=="COPY")
            parser = Audit()
            parser.feed(page)
            parser.close()
            rows[name] = status
        view = create(db,fixed())
        verify("open",view,"REVIEW")
        verify("missing",dict(view,job="absent"),"MISSING")
        resolve(db,view["job"],view["ticket"],"cancel")
        verify("cancel",view,"CANCELLED")
        assert resolve(db,view["job"],view["ticket"],"approve")["result"]=="CONFLICT"
        verify("later_approve",view,"CONFLICT","approve")
        view = create(db,fixed())
        resolve(db,view["job"],view["ticket"],"approve")
        verify("approved",view,"COPY")
        assert resolve(db,view["job"],view["ticket"],"cancel")["result"]=="CONFLICT"
        verify("later_cancel",view,"COPY","cancel")
        verify("wrong_diff",dict(view,patch="another"),"INVALID")
        verify("wrong_review",dict(view,ticket="another"),"INVALID")
        for col,bad in (("spec","{"),("content","bad"),("state","CANCELLED"),("ticket","old")):
            fresh = create(db,fixed())
            resolve(db,fresh["job"],fresh["ticket"],"approve")
            with closing(sqlite3.connect(db)) as con,con:
                con.execute("UPDATE reviews SET "+col+"=? WHERE job=?",(bad,fresh["job"]))
            verify("damaged_"+col,fresh,"INVALID")
        print("LAB_RESULT "+json.dumps(dict(method="state_report",tested=len(rows),missed=0,
              cases=rows),sort_keys=True))

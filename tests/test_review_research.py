import sqlite3
from contextlib import chdir, contextmanager, nullcontext
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.__main__ import automatic, solve
from axi.domains import research_review
from axi.storage import execute, ledger, report, submit
from axi.task import canonical, digest
from test_research_scope import build, cases, example


def take_snapshot():
    with ledger() as db:
        tables = {name: db.execute("SELECT * FROM "+name+" ORDER BY rowid").fetchall()
                  for name in ("tasks","receipts")}
    return tables, {str(p):p.read_bytes() for folder in (".axi/objects",".axi/workspaces")
                    for p in Path(folder).rglob("*") if p.is_file()}


@contextmanager
def damaged_copy():
    # Preserve the actual append-only receipts. Alter an isolated fixture only.
    db = sqlite3.connect(":memory:")
    try:
        with ledger() as real:
            for table in ("tasks","receipts"):
                rows = real.execute("SELECT * FROM "+table)
                columns = ",".join(field[0] for field in rows.description)
                db.execute(f"CREATE TABLE {table}({columns})")
                params = ",".join("?" for _ in rows.description)
                db.executemany(f"INSERT INTO {table} VALUES({params})",rows)
        db.commit()
        with patch("axi.storage.ledger", side_effect=lambda: nullcontext(db)):
            yield db
    finally:
        db.close()


def issue(task):
    run = submit(task)
    automatic(run)
    return run


def paths(run):
    final = report(run)["events"][-1]["detail"]
    return Path(".axi/objects")/final["artifact"], Path(".axi/workspaces")/run/final["path"]


class ReviewResearch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))

    def test_verdicts(self):
        labels = {"environment":"변경 검토", "keep":"현행 유지", "conflict":"자료 간 값 상충",
                  "empty":"적용 가능한 자료 없음", "expired_target":"유효기간 만료"}
        seen = []
        for name, docs, _, expected in cases():
            if name not in labels:
                continue
            task = build(docs,2)
            run = issue(task)
            before = take_snapshot()
            with patch("axi.model.Ollama.generate", side_effect=AssertionError("model")), \
                 patch("socket.getaddrinfo", side_effect=AssertionError("dns")), \
                 patch("socket.socket.connect", side_effect=AssertionError("network")):
                data = research_review(run)
            self.assertEqual(take_snapshot(), before)
            self.assertEqual(data["task_digest"], digest(task))
            self.assertEqual(data["artifact"], digest(data["result"]))
            summary = data["summary"]
            for term in (labels[name],"2026-12-25","batch_size","2.1","cpu-4",'현행 값 "8"',
                         "온라인 최신성 미확인","자동 적용 없음"):
                self.assertIn(term, summary)
            if name == "environment":
                self.assertIn("환경 불일치", summary)
                self.assertIn('후보 값 "16"',summary)
            for item in docs:
                self.assertIn(item["source_version"],summary)
                self.assertIn(item["url"],summary)
            if expected not in ("KEEP","REVIEW_CHANGE"):
                self.assertEqual(data["state"],"HOLD")
                self.assertNotIn("후보 값",summary)
            seen.append(name)
        self.assertEqual(set(labels),set(seen))
        print("REVIEW_CHECK",json.dumps(dict(cases=seen, unchanged=True)),flush=True)

    def test_manual_and_quoted(self):
        task = example()
        task["case"]["sources"][0]["value"] = "값\n현행 유지\u202e"
        run = submit(task)
        execute(run, solve)
        summary = research_review(run)["summary"]
        self.assertNotIn("\n현행 유지",summary)
        self.assertNotIn("\u202e",summary)
        self.assertIn(r"\n현행 유지\u202e",summary)

    def test_substitution(self):
        a = issue(example())
        changed = example()
        changed["case"]["current"] = "16"
        b = issue(changed)
        # A valid B artifact and matching B bytes cannot establish A's result.
        paths(a)[1].write_bytes(paths(b)[0].read_bytes())
        other = report(b)["events"][-1]["detail"]
        with damaged_copy() as db:
            db.execute("UPDATE receipts SET detail=? WHERE id=? AND state='COMPLETED'",
                       (canonical(other),a))
            db.commit()
            with self.assertRaisesRegex(ValueError,"result mismatch"):
                research_review(a)
        self.assertEqual(research_review(b)["result"]["recommendation"],"KEEP")

    def test_tampering(self):
        for what in ("task","receipt","state","route","missing","object","output"):
            with self.subTest(what=what):
                task = example()
                task["case"]["current"] = what
                run = issue(task)
                obj, out = paths(run)
                if what == "missing":
                    obj.unlink()
                elif what in ("object","output"):
                    (obj if what=="object" else out).write_bytes(b"{}")
                else:
                    with damaged_copy() as db:
                        if what in ("task","receipt"):
                            task["case"]["current"] = "modified"
                            db.execute("UPDATE tasks SET spec=? WHERE id=?", (canonical(task),run))
                            if what=="receipt":
                                db.execute("UPDATE tasks SET hash=? WHERE id=?", (digest(task),run))
                        elif what=="state":
                            db.execute("UPDATE receipts SET state='HOLD' WHERE state='COMPLETED' AND id=?",(run,))
                        else:
                            db.execute("UPDATE receipts SET detail='{}' WHERE state='EVALUATING' AND id=?",(run,))
                        db.commit()
                        with self.assertRaises(ValueError):
                            research_review(run)
                    continue
                with self.assertRaises((ValueError,OSError)):
                    research_review(run)

    def test_wrong_run(self):
        bad = example()
        del bad["case"]["sources"][0]["source_version"]
        run = submit(bad)
        with self.assertRaises(ValueError):
            automatic(run)
        for other in (run, issue(example(1)), submit(example()), "../other"):
            with self.assertRaises(ValueError):
                research_review(other)

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_review_menu(self):
        from axi.ui import Desk, tk
        from desktop_support import desktop_window
        desk = Desk(desktop_window(self,tk))
        self.addCleanup(desk.worker.shutdown)
        valid = issue(example())
        desk.refresh(valid)
        def click():
            desk.transfer_menu.invoke("연구 근거 재검토")
            return desk.view.get("1.0","end")
        self.assertIn("변경 검토",click())
        self.assertIn("환경 불일치",click())
        desk.result()
        self.assertIn("REVIEW_CHANGE",desk.view.get("1.0","end"))
        self.assertIn("변경 검토",click())
        paths(valid)[0].unlink()
        text = click()
        self.assertIn("확인할 수 없습니다",text)
        self.assertNotIn("변경 검토",text)
        self.assertNotIn("batch_size",text)
        held = example()
        held["case"]["sources"] = []
        desk.refresh(issue(held))
        self.assertIn("판단 보류",click())

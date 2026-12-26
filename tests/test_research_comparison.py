"""Offline decision changes across independently submitted research tasks."""
from contextlib import chdir
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from axi.domains import compare_research
from test_research_scope import example
from test_review_research import damaged_copy, issue, paths, take_snapshot


def make_run(docs, **changes):
    task = example()
    task["case"].update(sources=docs, **changes)
    return issue(task)


class ResearchComparison(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.a, self.b = example()["case"]["sources"]

    def test_changes(self):
        a,b = self.a,self.b
        peer = dict(b,environment="cpu-4",value="16")
        other = dict(peer,value="32")
        new = dict(a,value="24")
        keep = [dict(x,value="8") for x in (a,peer)]
        samples = [
            ("order", [a,b], [b,a], False, [], 0,0),
            ("same_url", [a], [dict(a,url="https://ONE.example.test:443/a#part")],False,[],0,0),
            ("excluded", [a,b], [a,dict(b,value="4",source_version="3")],False,["source_version","value"],0,0),
            ("dispute", [a,peer], [a,other], True, ["value"],0,0),
            ("resolved", [a,other], keep, True, ["value","value"],0,0),
            ("candidate", [a], [new], True, ["value"],0,0),
            ("replace", [a], [peer],False,[],1,1),
            ("query", [a], [dict(a,url=a["url"]+"?v=1")],False,[],1,1),
            ("version", [a], [dict(new,source_version="4")],True,["source_version","value"],0,0),
            ("scope", [a,b], [a,other],True,["environment"],0,0),
        ]
        for name,one,two,changed,fields,added,removed in samples:
            with self.subTest(name=name):
                left,right = make_run(one),make_run(two)
                before = take_snapshot()
                with patch("axi.model.Ollama.generate",side_effect=AssertionError("model")), \
                     patch("socket.socket.connect",side_effect=AssertionError("network")), \
                     patch("socket.getaddrinfo",side_effect=AssertionError("dns")):
                    result = compare_research(left,right)
                self.assertEqual(take_snapshot(),before)
                self.assertIs(result["decision_changed"],changed)
                self.assertFalse(result["date_changed"])
                actual = [k for row in result["edited"] for k in row["fields"]]
                self.assertEqual((actual,len(result["added"]),len(result["removed"])),(fields,added,removed))
                self.assertEqual(len(result["transitions"]),int(name=="scope"))
                for run in (left,right):
                    self.assertIn(run,result["summary"])
                pair = [result[k]["result"].get("recommendation","HOLD") for k in ("before","after")]
                if name=="dispute":
                    self.assertEqual(pair,["REVIEW_CHANGE","HOLD"])
                if name=="resolved":
                    self.assertEqual(pair,["HOLD","KEEP"])
                if name=="candidate":
                    self.assertEqual(pair,["REVIEW_CHANGE"]*2)
                    self.assertIn('후보 값 "24"',result["summary"])
                print("RESEARCH_DIFF",json.dumps(dict(case=name,pair=pair,changed=changed,fields=actual,
                      plus=added,minus=removed,transitions=len(result["transitions"]))),flush=True)

    def test_expiry(self):
        docs = [self.a]
        run = make_run(docs,as_of="2027-01-01")
        late = make_run(docs,as_of="2027-01-02")
        diff = compare_research(run,late)
        self.assertTrue(diff["date_changed"] and diff["decision_changed"])
        self.assertEqual(diff["edited"]+diff["removed"]+diff["added"],[])
        self.assertEqual(diff["transitions"],[dict(url=self.a["url"],before="applicable",after="expired")])
        self.assertIn("조건 일치 → 만료",diff["summary"])
        with self.assertRaises(ValueError):
            compare_research(late,run)

    def test_rejections(self):
        first = make_run([self.a])
        for other in [first, issue(example(1))]+[make_run([self.a],**{field:"different"})
                for field in ("subject","environment","current","target_version")]:
            with self.assertRaises(ValueError):
                compare_research(first,other)
        second = make_run([self.b])
        for run in (first,second):
            with damaged_copy() as db:
                db.execute("UPDATE tasks SET hash='bad' WHERE id=?",(run,))
                db.commit()
                with self.assertRaises(ValueError):
                    compare_research(first,second)
            output = paths(run)[1]
            saved = output.read_bytes()
            output.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                compare_research(first,second)
            output.write_bytes(saved)

    @unittest.skipUnless(os.name=="nt" or os.environ.get("DISPLAY"),"requires desktop")
    def test_compare_window(self):
        from axi.ui import Desk,tk
        from desktop_support import desktop_window
        first = make_run([self.a])
        last = make_run([self.a],as_of="2027-01-02")
        desk = Desk(desktop_window(self,tk))
        self.addCleanup(desk.worker.shutdown)
        desk.refresh(first)
        desk.transfer_menu.invoke("연구 비교 기준 지정")
        self.assertEqual(desk.research_base,first)
        desk.refresh(last)
        def show():
            desk.transfer_menu.invoke("선택한 연구와 비교")
            return desk.view.get("1.0","end")
        result = show()
        for phrase in (first,last,"판정 변경","조건 일치 → 만료","판단 보류","온라인 최신성 미확인"):
            self.assertIn(phrase,result)
        paths(first)[1].unlink()
        denied = show()
        self.assertNotIn("판정 변경",denied)
        self.assertNotIn("batch_size",denied)
        self.assertIn("원본",denied)

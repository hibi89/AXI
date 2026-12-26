import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.model import ModelError, Ollama, offline_ask


QUESTION = "비상 연락처"
NAME = "수첩.md"


def make_docs(root):
    docs = []
    for folder, line in (("private-A", "연락처 내선 123"), ("private-B", "비상 연락처 내선 321")):
        doc = root/folder/NAME
        doc.parent.mkdir()
        doc.write_text("안내\n"+line, encoding="utf8")
        docs.append(doc)
    return docs


class Ordinal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.docs = make_docs(Path(tmp.name))

    def test_source_mapping(self):
        base = offline_ask(QUESTION, self.docs)
        refs = base["excerpts"]
        self.assertEqual([(r["id"], r["document"]) for r in refs], [(1,2),(2,1)])
        for r in refs:
            self.assertEqual((r["file"],r["line"],r["column"]), (NAME,2,1))
            raw = self.docs[r["document"]-1].read_text(encoding="utf8").splitlines()[r["line"]-1]
            self.assertEqual(raw[r["column"]-1:], r["text"])
        with patch.object(Ollama, "generate", return_value=dict(answer="내선 321", sources=[1])) as model:
            draft = offline_ask(QUESTION, self.docs, "demo")
            self.assertEqual(draft["status"], "MODEL_DRAFT")
            self.assertEqual(draft["excerpts"], refs)
            self.assertEqual(refs[draft["sources"][0]-1]["document"], 2)
            prompt = model.call_args.args[0]
            self.assertNotIn(NAME, prompt)
            self.assertNotIn("private-", prompt + str(draft))
            self.assertNotIn('"document"', prompt)
            model.side_effect = ModelError("truncated_response")
            fallback = offline_ask(QUESTION, self.docs, "demo")
            self.assertEqual(fallback, dict(base, reason="truncated_response"))
            check = offline_ask(QUESTION, self.docs, "demo", recheck=base["input_receipt"])
            self.assertEqual(check, dict(base, rechecked=True))
            held = offline_ask(QUESTION, self.docs[::-1], "demo", recheck=base["input_receipt"])
            self.assertEqual(held["reason"], "inputs_changed")
            self.assertEqual(model.call_count, 2)
        self.assertNotIn("document", offline_ask(QUESTION, self.docs[:1])["excerpts"][0])
        print("DOC_MAPPING", json.dumps(dict(rank=[r["document"] for r in refs], cited=2,
              reversed=held["reason"], rechecked=check["rechecked"])), flush=True)

    def test_original_index(self):
        self.docs[0].write_text("관련 없는 문장", encoding="utf8")
        self.docs[1].write_text("가"*480+"비상 연락처 내선 321", encoding="utf8")
        ref, = offline_ask(QUESTION, self.docs)["excerpts"]
        self.assertEqual((ref["document"],ref["column"]), (2,481))

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_window_add(self):
        from axi.ui import Desk, OfflineQuestions, tk
        from desktop_support import desktop_window
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        box = OfflineQuestions(desk)
        box.question.insert("1.0", QUESTION)
        def click(button):
            button.invoke()
            self.assertEqual(str(box.add["state"]), "disabled")
            box.pending.result(timeout=5)
            box.poll()
            return box.out.get("1.0","end")
        paths = [(str(d),) for d in self.docs]
        with patch("axi.ui.filedialog.askopenfilenames", side_effect=paths+[(),paths[1]*7]):
            box.choose.invoke()
            self.assertIn("123", click(box.ask))
            box.add.invoke()
            self.assertNotIn("123",box.out.get("1.0","end"))
            box.add.invoke()
            box.add.invoke()
            self.assertEqual(tuple(box.files), paths[0]+paths[1])
            self.assertIn("8개",box.out.get("1.0","end"))
        self.assertIn("문서 2 · 수첩.md", box.names.get())
        box.model.insert(0,"demo")
        with patch("axi.ui.messagebox.askyesno", return_value=True), \
             patch.object(Ollama,"generate",side_effect=ModelError("truncated_response")):
            output = click(box.ask)
        self.assertIn("전송이 끊겨",output)
        self.assertIn("[1] 문서 2 · 수첩.md · 2행 1열",output)
        self.assertIn("[2] 문서 1 · 수첩.md · 2행 1열",output)
        self.assertNotIn("private-",output+box.names.get())
        self.assertIn("내용 일치", click(box.recheck))
        box.clear.invoke()
        self.assertFalse(box.files)
        self.assertNotIn("321",box.out.get("1.0","end"))

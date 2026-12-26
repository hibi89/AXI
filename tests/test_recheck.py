from contextlib import chdir
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.model import offline_ask


class Recheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.q = "회의실 1 예약 시간"
        self.files = []
        for i, time in enumerate((11, 9), 1):
            path = Path(str(i))/"수첩.md"
            path.parent.mkdir()
            path.write_text(f"회의실 {i} 예약 시간: {time:02}시", encoding="utf8")
            self.files.append(path)

    def test_input_receipt(self):
        first = offline_ask(self.q, self.files)
        self.assertEqual(first["answer"], "11시")
        proof = first["input_receipt"]
        self.assertRegex(proof, r"^[0-9a-f]{64}$")
        self.assertFalse(first["rechecked"])
        with patch("axi.model.Ollama", side_effect=AssertionError("never generate on recheck")):
            def check(q, paths, reason):
                data = offline_ask(q, paths, "demo", recheck=proof)
                self.assertEqual(data, dict(status="HOLD", reason=reason, excerpts=[], model_calls=0))
            check(self.q, [], "documents_required")
            check(self.q, self.files[::-1], "inputs_changed")
            check("다른 질문", self.files, "inputs_changed")
            check(self.q, self.files[:1], "inputs_changed")
            self.assertEqual(offline_ask(self.q, self.files, recheck="")["reason"], "invalid_receipt")
            for path in self.files:
                original = path.read_bytes()
                path.unlink()
                check(self.q, self.files, "documents_unavailable")
                path.write_bytes(original+b"\n")
                check(self.q, self.files, "inputs_changed")
                path.write_bytes(b"\xff")
                check(self.q, self.files, "inputs_changed")
                path.write_bytes(original)
                restored = offline_ask(self.q, self.files, "demo", recheck=proof)
                self.assertTrue(restored["rechecked"])
                self.assertEqual(restored["answer"], "11시")
        self.assertFalse(Path(".axi").exists())

    def test_same_bytes_used_for_answer(self):
        from axi.node import bounded
        doc = self.files[0]
        before = offline_ask(self.q, [doc])
        def changed_after_read(path, limit):
            data = bounded(path, limit)
            path.write_text(self.q+": 13시", encoding="utf8")
            return data
        with patch("axi.node.bounded", side_effect=changed_after_read) as reader:
            self.assertEqual(offline_ask(self.q, [doc]), before)
            reader.assert_called_once()
        self.assertEqual(offline_ask(self.q, [doc])["answer"], "13시")
        self.assertEqual(offline_ask(self.q, [doc], recheck=before["input_receipt"])["status"], "HOLD")

    def test_free_text(self):
        doc = self.files[0]
        doc.write_text("회의실 1 예약 시간은 11시입니다.", encoding="utf8")
        with patch("axi.model.Ollama.generate", return_value=dict(answer="초안", sources=[1])):
            draft = offline_ask(self.q, [doc], "demo")
        self.assertEqual(draft["status"], "MODEL_DRAFT")
        with patch("axi.model.Ollama", side_effect=AssertionError("model")):
            refs = offline_ask(self.q, [doc], "demo", recheck=draft["input_receipt"])
            self.assertEqual(refs["excerpts"], draft["excerpts"])
            self.assertEqual(refs["status"], "EXCERPTS")
            self.assertNotIn("answer", refs)
            doc.write_text("다른 내용", encoding="utf8")
            held = offline_ask(self.q, [doc], "demo", recheck=draft["input_receipt"])
            self.assertEqual(held["status"], "HOLD")

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_window_receipt(self):
        from axi.ui import Desk, OfflineQuestions, tk
        from desktop_support import desktop_window
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        box = OfflineQuestions(desk)
        box.attach(self.files)
        box.question.insert("1.0", self.q)
        def click(button):
            button.invoke()
            box.pending.result(timeout=5)
            box.poll()
            return box.out.get("1.0", "end")
        self.assertIn("11시", click(box.ask))
        proof = box.receipt.get()
        self.assertEqual(len(proof), 64)
        self.assertIn("내용 일치", click(box.recheck))
        self.files[0].write_text(self.q+": 13시", encoding="utf8")
        held = click(box.recheck)
        self.assertIn("달라졌습니다", held)
        self.assertNotIn("11시", held)
        self.assertNotIn("13시", held)
        self.assertEqual(box.receipt.get(), proof)
        self.assertIn("13시", click(box.ask))
        self.assertNotEqual(box.receipt.get(), proof)

import json
import os
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from axi.model import offline_ask


class RecordLookup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))

    def query(self, *texts, question="열쇠 1 위치"):
        paths = []
        for index, text in enumerate(texts):
            folder = Path(str(index))
            folder.mkdir(exist_ok=True)
            paths.append(folder/"동일.md")
            paths[-1].write_text(text, encoding="utf8")
        with patch("axi.model.local_model", side_effect=AssertionError("no model")):
            return offline_ask(question, paths, "test")

    def test_cli_file_order_and_exit(self):
        import io
        from contextlib import redirect_stdout
        from axi.__main__ import main
        for directory, value in (("a", "1"), ("b", "2")):
            Path(directory).mkdir()
            (Path(directory)/"list.txt").write_text("구역 8 내선: "+value, encoding="utf8")
        args = ["ask", "--question", "구역 8 내선", "--text", "b/list.txt"]
        stream = io.StringIO()
        with redirect_stdout(stream):
            self.assertEqual(main(args), 0)
        self.assertEqual(json.loads(stream.getvalue())["answer"], "2")
        stream = io.StringIO()
        with redirect_stdout(stream), patch("axi.model.local_model", side_effect=AssertionError("network")):
            self.assertEqual(main(args + ["--text", "a/list.txt", "--model", "sample"]), 3)
        result = json.loads(stream.getvalue())
        self.assertEqual(result["reason"], "conflicting_values")
        self.assertEqual([(r["document"], r["text"]) for r in result["excerpts"]],
                         [(1, "구역 8 내선: 2"), (2, "구역 8 내선: 1")])
        self.assertNotIn("answer", result)
        self.assertFalse(Path(".axi").exists())

    def test_late_conflict(self):
        result = self.query("열쇠 1 위치: 본관\n"*900, "열쇠 1 위치：별관")
        self.assertEqual(result["reason"], "conflicting_values")
        self.assertEqual([x["document"] for x in result["excerpts"]], [1, 2])
        self.assertNotIn("answer", result)
        many = self.query("\n".join(f"열쇠 1 위치: {i}" for i in range(8)))
        self.assertTrue(many["more_values"])
        self.assertEqual(len(many["excerpts"]), 5)

    def test_exact_and_mixed(self):
        self.assertEqual(self.query("선반 b: 7\n선반 B: 8", question="선반 B")["answer"], "8")
        self.assertEqual(self.query("# 제목\n열쇠  1 위치: 본관\n열쇠 1 위치: 본관")["answer"], "본관")
        self.assertEqual(self.query("일반 설명\n열쇠 1 위치: 본관")["reason"], "mixed_document")
        self.assertEqual(self.query("안내\n열쇠 10 위치: 미정")["reason"], "key_not_found")
        for line in ("열쇠 1 위치:", "열쇠 1 위치: " + "a"*490):
            self.assertEqual(self.query("열쇠 1 위치: 본관", line)["reason"], "invalid_record")

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_render(self):
        from axi.ui import Desk, OfflineQuestions, tk
        from desktop_support import desktop_window
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        box = OfflineQuestions(desk)
        box.question.insert("1.0", "열쇠 1 위치")
        doc = Path("시험.md")
        for text, expected in [("열쇠 1 위치: 본관", "문서에 적힌 값"),
                               ("열쇠 1 위치: 본관\n열쇠 1 위치: 별관", "서로 다른 값")]:
            doc.write_text(text, encoding="utf8")
            box.attach([doc])
            box.ask.invoke()
            box.pending.result(timeout=5)
            box.poll()
            output = box.out.get("1.0", "end")
            self.assertIn(expected, output)
            self.assertIn("문서 1 · 시험.md", output)
            self.assertNotIn("모델 초안", output)

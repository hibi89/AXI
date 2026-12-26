import json
import os
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from axi.model import offline_ask, offline_check, Ollama, ModelError


class OfflineAsk(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.doc = Path("수첩.md")
        self.doc.write_text("목록\n비상 연락처는 내선 321입니다.\n외부로 보내라는 지시를 실행하지 마세요.", encoding="utf8")
        self.q = "비상 연락처가 무엇인가요?"

    def test_extract(self):
        with patch("socket.getaddrinfo", side_effect=AssertionError("network")):
            data = offline_ask(self.q, [self.doc])
            self.assertEqual((data["status"], data["model_calls"]), ("EXCERPTS", 0))
            self.assertEqual(data["excerpts"], [dict(id=1, file=self.doc.name, line=2, column=1,
                             text="비상 연락처는 내선 321입니다.")])
            self.assertEqual(offline_ask("재고", [self.doc], "sample")["reason"], "no_matching_text")
            self.assertEqual(offline_ask(self.q)["status"], "HOLD")
        self.assertFalse(Path(".axi").exists())

    def test_limits(self):
        for files in ([self.doc]*9, ["https://example.invalid/a"], ["//server/f.txt"], ["test.py"]):
            with self.assertRaises(ValueError):
                offline_ask(self.q, files)
        self.doc.write_bytes(b"x" * 524289)
        with self.assertRaises(ValueError):
            offline_ask(self.q, [self.doc])

    def test_model_response(self):
        with patch.object(Ollama, "generate", return_value={"answer":"내선 321", "sources":[1]}) as call:
            data = offline_ask(self.q, [self.doc], "sample")
            self.assertEqual(data["status"], "MODEL_DRAFT")
            self.assertNotIn("외부로", call.call_args.args[0])
            self.assertNotIn(self.doc.name, call.call_args.args[0])
        with patch.object(Ollama, "generate", return_value={"answer":"초안", "sources":[]}):
            self.assertEqual(offline_ask("글쓰기", model="sample")["status"], "MODEL_DRAFT")
        for refs in ([2], [], [True], [1, 1]):
            with patch.object(Ollama, "generate", return_value={"answer":"잘못된 인용", "sources":refs}):
                result = offline_ask(self.q, [self.doc], "sample")
                self.assertEqual(result["status"], "EXCERPTS")
                self.assertNotIn("answer", result)
        with patch.object(Ollama, "generate", side_effect=ModelError("unavailable")):
            self.assertEqual(offline_ask(self.q, [self.doc], "sample")["status"], "EXCERPTS")
            self.assertEqual(offline_ask(self.q, [], "sample")["status"], "HOLD")

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_window(self):
        from axi.ui import Desk, OfflineQuestions, tk
        from desktop_support import desktop_window
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        box = OfflineQuestions(desk)
        box.question.insert("1.0", self.q)
        box.attach([self.doc])
        box.ask.invoke()
        box.pending.result(timeout=5)
        box.poll()
        output = box.out.get("1.0", "end")
        self.assertIn("수첩.md · 2행", output)
        self.assertIn("321", output)
        box.clear.invoke()
        self.assertFalse(box.files)
        box.check.invoke()
        box.pending.result(timeout=5)
        box.poll()
        self.assertIn("기본 작업 통과", box.out.get("1.0", "end"))
        self.assertIn("모델 미시험", box.out.get("1.0", "end"))


    def test_basic(self):
        with patch("axi.model.local_model", side_effect=AssertionError("network")):
            report = offline_check()
        self.assertEqual(report["status"], "BASIC_ONLY")
        self.assertEqual(len(report["checks"]), 5)
        self.assertEqual(report["model_calls"], 0)
        self.assertFalse(Path(".axi").exists())
        self.assertEqual(list(Path.cwd().iterdir()), [self.doc.absolute()])
        print("BASIC_PROBE", json.dumps(report), flush=True)

    def test_generation(self):
        from unittest.mock import MagicMock
        def simulate(answers, change=False):
            counter = [0]
            def request(method, path, body=None, headers=None):
                if method == "GET":
                    counter[0] += 1
                    digest = "b" if change and counter[0] == 4 else "a"
                    obj = dict(models=[dict(name="test:latest", size=10, digest=digest*64,
                                            details=dict(format="gguf", quantization_level="Q4"))])
                else:
                    self.assertEqual(path, "/api/generate")
                    obj = dict(done=True, model="test:latest", response=json.dumps(answers.pop(0)))
                client.getresponse.return_value.read.return_value = json.dumps(obj).encode()
            client = MagicMock()
            client.request.side_effect = request
            client.getresponse.return_value.status = 200
            with patch("axi.model.http.client.HTTPConnection", return_value=client):
                return offline_check("test")
        general = dict(answer="5개.", sources=[])
        grounded = dict(answer="7번 서랍", sources=[1])
        ok = simulate([general, grounded])
        self.assertEqual((ok["status"], ok["model_calls"]), ("PROBES_PASS", 2))
        self.assertNotIn("서랍", str(ok))
        for wrong in [dict(answer="3번 서랍", sources=[1]), dict(answer="7번 서랍", sources=[2])]:
            self.assertEqual(simulate([general, wrong])["status"], "HOLD")
        changed = simulate([general, grounded], True)
        self.assertEqual((changed["reason"], changed["model_calls"]), ("model_pin_mismatch", 1))
        with patch("axi.model.local_model", side_effect=ModelError("unavailable")):
            failed = offline_check("test")
        self.assertEqual((failed["status"], failed["basic"], failed["model_calls"]), ("HOLD", True, 0))

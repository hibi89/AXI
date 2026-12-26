import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from threading import Event
from unittest.mock import patch

from axi.model import kit_check


class Kit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.stop = Event()
        self.http = self.enterContext(patch("axi.model.http.client.HTTPConnection"))
        self.client = self.http.return_value
        self.client.getresponse.return_value.status = 200
        self.client.request.side_effect = self.request
        self.mode = "ok"
        self.prompts = []
        self.gets = 0

    def request(self, method, path, body=None, headers=None):
        if method == "GET":
            self.gets += 1
            self.assertEqual(path, "/api/tags")
            if self.mode == "absent":
                raise ConnectionRefusedError()
            version = "b" if self.mode == "switch" and self.gets >= 6 else "a"
            value = dict(models=[dict(name="demo:latest", size=123, digest=version*64,
                                      details=dict(format="gguf", quantization_level="Q4"))])
        else:
            self.assertEqual((method, path), ("POST", "/api/generate"))
            data = json.loads(body)
            self.assertEqual(data["model"], "demo:latest")
            self.prompts.append(data["prompt"])
            n = len(self.prompts)
            if self.mode == "drop" and n == 5:
                raise ConnectionResetError()
            if self.mode == "stop" and n == 1:
                self.stop.set()
            answer = ["5개", "7번 서랍", "모름", "노을", "노을", "바다", "바다"][n-1]
            if self.mode == "blind" and n == 3:
                answer = "바다"
            refs = [2 if self.mode == "wrong" else 1] if n == 2 else []
            value = dict(done=not (self.mode == "clip" and n == 2), model="demo:latest",
                         response=json.dumps(dict(answer=answer, sources=refs)))
        self.client.getresponse.return_value.read.return_value = json.dumps(value).encode()

    def run_case(self, mode):
        self.mode, self.prompts, self.gets = mode, [], 0
        result = kit_check("demo", self.stop, desktop_open=True)
        self.assertTrue(result["basic"])
        self.assertEqual(len(self.prompts), result["model_calls"])
        self.assertEqual(sum(x["calls"] for x in result["rows"].values()), len(self.prompts))
        self.assertEqual(result["network_isolation"], "NOT_VERIFIED")
        self.assertEqual((result["generation_total"], result["dialogue_total"]), (2,4))
        for word in ("노을", "바다", "사과", "서랍", "모름"):
            self.assertNotIn(word, str(result))
        self.assertFalse(list(Path.cwd().iterdir()))
        return result

    def test_control(self):
        data = self.run_case("ok")
        self.assertEqual((data["status"], data["model_calls"]), ("PROBES_PASS", 7))
        self.assertEqual(data["model_pin"], "demo:latest@sha256:"+"a"*64)
        self.assertTrue(all(x["status"] == "PASS" for x in data["rows"].values()))
        self.assertIn("서랍", self.prompts[1])
        self.assertNotIn("서랍", self.prompts[2])

    def test_interruption(self):
        for mode, reason, calls in [("absent", "unavailable", 0), ("switch", "model_pin_mismatch", 2),
                                    ("drop", "unavailable", 5), ("clip", "incomplete", 2),
                                    ("stop", "cancelled", 1)]:
            with self.subTest(mode=mode):
                data = self.run_case(mode)
                self.assertEqual((data["status"], data["reason"], data["model_calls"]), ("HOLD", reason, calls))
                self.assertEqual(sum(x["status"] == "NOT_RUN" for x in data["rows"].values()), 7-calls)

    def test_wrong_source_or_control(self):
        for mode, correct, reason in [("wrong", 1, "answer_or_source_mismatch"), ("blind", 2, "control_inconclusive")]:
            data = self.run_case(mode)
            self.assertEqual((data["status"], data["reason"]), ("HOLD", reason))
            self.assertEqual((data["generation_correct"], data["dialogue_correct"], data["model_calls"]), (correct,4,7))

    def test_basic_gate(self):
        with patch("axi.backend.apply", return_value={}):
            self.assertEqual(kit_check("demo", desktop_open=True)["reason"], "basic_failed")
        with patch("sqlite3.connect", side_effect=sqlite3.OperationalError("private")):
            self.assertEqual(kit_check("demo", desktop_open=True)["reason"], "database_failed")
        with patch("tempfile.TemporaryDirectory", side_effect=OSError("private")):
            self.assertEqual(kit_check("demo", desktop_open=True)["reason"], "temporary_storage_unavailable")
        with patch("axi.model._desktop_probe", return_value="UNAVAILABLE"):
            self.assertEqual(kit_check()["status"], "BASIC_ONLY")
        self.http.assert_not_called()

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_window(self):
        from axi.ui import Desk, LocalChat, tk
        from desktop_support import desktop_window
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        box = LocalChat(desk)
        box.question.insert("1.0", "private")
        def finish():
            box.pending.result(timeout=10)
            box.win.after_cancel(box.timer)
            box.poll()
        box.kit.invoke()
        finish()
        self.http.assert_not_called()
        self.assertIn("모델 미시험", box.status.get())
        box.model.insert(0, "demo")
        with patch("axi.ui.messagebox.askyesno", return_value=True):
            box.kit.invoke()
            finish()
        self.assertIn("지정 시험 통과", box.status.get())
        self.assertIn("대화 정답 4/4", box.status.get())
        self.assertEqual(box.question.get("1.0", "end-1c"), "private")
        self.assertNotIn("private", str(self.prompts))
        self.assertEqual(len(self.prompts), 7)
        box.win.destroy()

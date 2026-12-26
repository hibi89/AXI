import json
import os
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from axi.model import Conversation, Ollama, offline_ask


FIRST = "앞으로 이 대화에서 가상의 상자 이름은 노을이야. 이름만 답해."
FOLLOW = "그 상자 이름을 다시 말해 줘."


class Chat(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.sent = []
        self.version = "a"
        self.answer = "노을"
        self.done = True
        client = self.enterContext(patch("axi.model.http.client.HTTPConnection")).return_value
        client.getresponse.return_value.status = 200
        def stub(method, path, body=None, headers=None):
            if method == "GET":
                self.assertEqual(path, "/api/tags")
                obj = dict(models=[dict(name="local:latest", size=123, digest=self.version*64,
                                        details=dict(format="gguf", quantization_level="Q4"))])
            else:
                self.assertEqual(path, "/api/generate")
                data = json.loads(body)
                self.sent.append(data["prompt"])
                obj = dict(done=self.done, model="local:latest",
                           response=json.dumps(dict(answer=self.answer)))
            client.getresponse.return_value.read.return_value = json.dumps(obj).encode()
        client.request.side_effect = stub

    def context(self):
        return json.loads(self.sent[-1].split("\n", 1)[1])

    def test_turns(self):
        chat = Conversation("local")
        self.assertEqual(chat.send(FIRST)["answer"], "노을")
        self.assertEqual(self.context(), dict(history=[], question=FIRST))
        self.assertEqual(chat.send(FOLLOW)["prior_pairs"], 1)
        self.assertEqual(self.context(), dict(question=FOLLOW, history=[
            dict(role="user", content=FIRST), dict(role="assistant", content="노을")]))
        other = Conversation("local")
        other.send(FOLLOW)
        self.assertEqual(self.context()["history"], [])
        offline_ask(FOLLOW, model="local")
        self.assertNotIn("노을", self.sent[-1])
        chat.clear()
        self.assertEqual(chat.send(FOLLOW)["turn"], 1)
        self.assertNotIn("노을", self.sent[-1])
        chat.clear(close=True)
        self.assertEqual(chat.send("stop")["reason"], "closed")
        self.assertEqual(list(Path.cwd().iterdir()), [])
        print("CHAT_CONTEXT", json.dumps(dict(first=0, second=1, isolated=0, cleared=0,
              stored_files=0, protocol="stub")), flush=True)

    def test_failures(self):
        from axi.model import ModelError
        chat = Conversation("local")
        chat.send(FIRST)
        self.version = "b"
        self.assertEqual(chat.send("changed")["reason"], "model_changed")
        self.assertEqual(len(self.sent), 1)
        self.version = "a"
        with patch("axi.model.local_model", side_effect=ModelError("unavailable")):
            self.assertEqual(chat.send("offline")["reason"], "unavailable")
        self.done = False
        self.assertEqual(chat.send("partial")["reason"], "incomplete")
        self.done = True
        self.answer = ""
        self.assertEqual(chat.send("empty")["reason"], "invalid_answer")
        self.answer = "노을"
        self.assertEqual(chat.send(FOLLOW)["prior_pairs"], 1)
        self.assertEqual([x["content"] for x in self.context()["history"]], [FIRST, "노을"])
        self.assertEqual(chat.send("가"*2049)["reason"], "question_limit")

    def test_bounds(self):
        chat = Conversation("local")
        for i in range(10):
            result = chat.send("turn " + str(i))
        self.assertEqual((result["prior_pairs"], result["omitted"]), (8, 1))
        self.assertEqual(self.context()["history"][0]["content"], "turn 1")
        self.answer = "긴"*1600
        for i in range(5):
            result = chat.send("가"*800)
            self.assertLessEqual(len(self.sent[-1].encode()), chat.max_bytes)
        self.assertEqual(result["prior_pairs"], 1)
        self.assertEqual([row["role"] for row in self.context()["history"]], ["user", "assistant"])
        self.assertEqual(chat.send("\x01"*2048)["reason"], "question_limit")

    def test_close_in_flight(self):
        chat = Conversation("local")
        original = Ollama.generate
        def interrupted(engine, prompt):
            reply = original(engine, prompt)
            self.assertEqual(chat.send("overlap")["reason"], "busy")
            chat.clear(close=True)
            return reply
        with patch("axi.model.Ollama.generate", interrupted):
            self.assertEqual(chat.send(FIRST)["reason"], "discarded")
        self.assertEqual(chat.send(FOLLOW)["reason"], "closed")
        self.assertFalse(chat._pairs)

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_window(self):
        from axi.ui import Desk, LocalChat, tk
        from desktop_support import desktop_window
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        box = LocalChat(desk)
        box.model.insert(0, "local")
        def send(text):
            box.question.insert("1.0", text)
            box.send_button.invoke()
            box.pending.result(timeout=5)
            box.win.after_cancel(box.timer)
            box.poll()
        with patch("axi.ui.messagebox.askyesno", return_value=True):
            send(FIRST)
            send(FOLLOW)
            self.assertIn("1쌍 전달", box.status.get())
            self.assertIn("노을", box.out.get("1.0", "end"))
            box.reset.invoke()
            self.assertFalse(box.out.get("1.0", "end").strip())
            send(FOLLOW)
            self.assertEqual(self.context()["history"], [])
            chat = box.chat
            box.win.destroy()
            self.assertEqual(chat.send(FOLLOW)["reason"], "closed")

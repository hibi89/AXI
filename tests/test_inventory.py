import json
import os
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

from axi.model import Conversation, list_local_models, local_model


def row(name="demo:latest", **opts):
    return dict(dict(name=name, size=321, digest="a"*64,
                     details=dict(format="gguf", quantization_level="Q4")), **opts)


class Inventory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.http = self.enterContext(patch("axi.model.http.client.HTTPConnection"))
        self.client = self.http.return_value
        self.reply = self.client.getresponse.return_value
        self.reply.status = 200
        self.items([row()])

    def items(self, rows):
        self.reply.read.return_value = json.dumps(dict(models=rows)).encode()

    def test_mixed(self):
        rows = [row("two:1"), row(), row("dup:a"), row("dup:a", remote_model="private"),
                row("remote:a", remote_host="private"), row("cloud:x"), row("invalid:x", size=True),
                row("bad:a", digest=[]), row("bad:b", details={}), row("bad:c", model="private"),
                row(["bad"]), {}, row("bad:d", size=2**63), row("bad:e", details=None)]
        for ordered in (rows, rows[::-1]):
            self.items(ordered)
            self.http.reset_mock()
            data = list_local_models()
            self.http.assert_called_once_with("127.0.0.1", 11434, timeout=5)
            self.client.request.assert_called_once_with("GET", "/api/tags")
            self.client.close.assert_called_once()
            self.assertEqual(data["excluded"], len(rows)-2)
            self.assertNotIn("private", str(data))
            self.assertEqual([x["name"] for x in data["candidates"]], ["demo:latest", "two:1"])
            for item in data["candidates"]:
                self.assertEqual(local_model(item["pin"]), local_model(item["name"]))
        self.assertEqual(list(Path.cwd().iterdir()), [])

    def test_failures(self):
        for value, reason in [(b'{"models":[]}', "empty_inventory"),
                              (b'{"models":[{}]}', "no_local_candidates"),
                              (b"private", "invalid_inventory"),
                              (b"x"*1048577, "inventory_too_large"),
                              (TimeoutError(), "timeout"), (ConnectionRefusedError(), "unavailable")]:
            self.reply.read.return_value = value
            self.reply.read.side_effect = value if isinstance(value, Exception) else None
            data = list_local_models()
            self.assertEqual((data["reason"], data["candidates"]), (reason, []))
            self.assertNotIn("private", str(data))
        self.reply.read.side_effect = None
        self.reply.status = 500
        self.items([row()])
        self.assertEqual(list_local_models()["reason"], "inventory_failed")

    def test_switch(self):
        pin = list_local_models()["candidates"][0]["pin"]
        self.items([row(digest="b"*64)])
        self.assertEqual(Conversation(pin).send("private")["reason"], "model_pin_mismatch")
        self.assertEqual([x.args for x in self.client.request.call_args_list], [("GET", "/api/tags")]*2)

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_picker(self):
        from axi.ui import Desk, LocalChat, tk
        from desktop_support import desktop_window
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        box = LocalChat(desk)
        self.http.assert_not_called()
        box.question.insert("1.0", "private")
        def finish():
            box.pending.result(timeout=5)
            box.win.after_cancel(box.timer)
            box.poll()
        def select():
            box.refresh.invoke()
            finish()
            self.assertFalse(box.model.get())
            box.choices.current(0)
            box.choices.event_generate("<<ComboboxSelected>>")
            self.assertEqual(box.model.get(), "demo:latest@sha256:"+"a"*64)
        select()
        self.client.request.side_effect = ConnectionRefusedError()
        box.refresh.invoke()
        finish()
        self.assertFalse(box.model.get() or box.choices.get() or box.candidates)
        self.assertEqual(box.question.get("1.0", "end-1c"), "private")
        self.client.request.side_effect = None
        select()
        self.items([row(digest="b"*64)])
        with patch("axi.ui.messagebox.askyesno", return_value=True):
            box.send_button.invoke()
            finish()
        self.assertIn("model_pin_mismatch", box.status.get())
        self.assertTrue(box.refresh.instate(["disabled"]))
        self.assertEqual([x.args for x in self.client.request.call_args_list], [("GET", "/api/tags")]*4)
        box.reset.invoke()
        self.assertFalse(box.refresh.instate(["disabled"]))
        box.win.destroy()

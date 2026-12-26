import contextlib
import io
import json
import unittest
from unittest.mock import patch

from axi.__main__ import main
from axi.model import ModelError, Ollama


class Inventory(unittest.TestCase):
    def setUp(self):
        mock = patch("axi.model.http.client.HTTPConnection")
        self.addCleanup(mock.stop)
        self.client = mock.start().return_value
        self.reply = self.client.getresponse.return_value
        self.reply.status = 200
        self.item = dict(name="demo:latest", digest="1"*64, size=987,
                         details=dict(format="gguf", quantization_level="Q4_K_M"))

    def inventory(self, *items):
        return json.dumps(dict(models=items)).encode()

    def test_hold_without_prompt(self):
        for items in ([], [self.item]*2, [dict(self.item, remote_host="remote")],
                      [dict(self.item, remote_model="remote")], [dict(self.item, size=0)],
                      [dict(self.item, digest="unknown")], [dict(self.item, details={})]):
            self.reply.read.return_value = self.inventory(*items)
            model = Ollama("demo")
            with self.assertRaises(ModelError):
                model.generate("private")
            self.assertFalse(model.history)
        self.assertEqual(self.client.request.call_count, 7)
        for call in self.client.request.call_args_list:
            self.assertEqual(call.args, ("GET", "/api/tags"))

    def test_cloud_rejected_before_connection(self):
        with self.assertRaises(ModelError):
            Ollama("demo:cloud").generate("private")
        self.client.request.assert_not_called()

    def test_changed_model(self):
        self.reply.read.side_effect = [self.inventory(self.item), b'{"done":true,"model":"demo:latest","response":"{}"}',
                                       self.inventory(self.item),
                                       self.inventory(dict(self.item, digest="2"*64))]
        model = Ollama("demo", limit=2)
        model.generate("first")
        with self.assertRaisesRegex(ModelError, "model_changed"):
            model.generate("second")
        self.assertEqual(len(model.history), 1)
        self.assertEqual([x.args[0] for x in self.client.request.call_args_list], ["GET", "POST", "GET", "GET"])

    def test_final_reply(self):
        for name in ("demo:latest", "other", None):
            data = dict(done=True, response='{"value":123}', eval_count=4)
            if name:
                data["model"] = name
            self.reply.read.side_effect = [self.inventory(self.item), json.dumps(data).encode(),
                                           self.inventory(dict(self.item, digest="2"*64))]
            model = Ollama("demo")
            reason = "model_changed" if name == "demo:latest" else "response_model_mismatch"
            with self.assertRaisesRegex(ModelError, reason):
                model.generate("only")
            self.assertEqual(model.history[0]["status"], "failed")
            self.assertEqual(model.history[0]["eval_tokens"], 4)
            self.assertFalse(model.history[0]["identity_verified"])

    def test_explicit_pin(self):
        self.reply.read.return_value = self.inventory(self.item)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["doctor", "--model", "demo"]), 0)
        pin = json.loads(out.getvalue())["model_pin"]
        self.assertEqual(pin, "demo:latest@sha256:" + "1"*64)
        with self.assertRaisesRegex(ModelError, "model_pin_mismatch"):
            Ollama(pin.replace("1", "2")).generate("must not send")
        with self.assertRaises(ValueError):
            Ollama(pin[:-1])
        self.assertTrue(all(c.args[0] == "GET" for c in self.client.request.call_args_list))
        data = dict(done=True, model="demo:latest", response='{"value":12}')
        self.reply.read.side_effect = [self.inventory(self.item), json.dumps(data).encode(),
                                       self.inventory(self.item)]
        self.assertEqual(Ollama(pin).generate("example"), {"value":12})
        sent = self.client.request.call_args_list[-2].args
        self.assertEqual(json.loads(sent[2])["model"], "demo:latest")

    def test_clipped_json(self):
        data = dict(done=True, model="demo:latest", response="{}", done_reason="length", eval_count=256)
        self.reply.read.side_effect = [self.inventory(self.item), json.dumps(data).encode(),
                                       self.inventory(self.item)]
        model = Ollama("demo")
        with self.assertRaisesRegex(ModelError, "generation_limit"):
            model.generate("example")
        self.assertEqual(model.history[0]["eval_tokens"], 256)
        self.assertTrue(model.history[0]["identity_verified"])
        self.assertEqual(model.history[0]["status"], "failed")

    def test_diagnostic(self):
        for items, code in (([], 3), ([self.item], 0)):
            self.reply.read.return_value = self.inventory(*items)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["doctor", "--model", "demo"]), code)
            result = json.loads(out.getvalue())
            self.assertEqual(result["model"], "NOT_RUN")
            if code:
                self.assertIn("hold", result)
            else:
                self.assertEqual(result["inventory"]["quantization"], "Q4_K_M")

"""Synthetic wire responses. Exercise the stdlib HTTP parser, including incomplete bodies."""
import http.client
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.model import offline_ask


def wire(data, mode):
    body = json.dumps(data).encode()
    if mode == "broken":
        return wire(data, "chunked")[:-5]
    if mode == "chunked":
        return (b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
                + b"%x\r\n" % len(body) + body + b"\r\n0\r\n\r\n")
    if mode == "close":
        return b"HTTP/1.0 200 OK\r\n\r\n" + body
    size = len(body) + (8 if mode == "short" else 0)
    return b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n" % size + (body[:-9] if mode == "cut" else body)


class Wire:
    def __init__(self, data):
        self.data = data

    def makefile(self, *args):
        return io.BytesIO(self.data)


def payload(stage, docs=True):
    if stage == 2:
        return dict(model="demo:latest", done=True,
                    response=json.dumps(dict(answer="내선 321", sources=[1] if docs else [])))
    return dict(models=[dict(name="demo:latest", digest="a"*64, size=42,
                             details=dict(format="gguf", quantization_level="Q4"))])


class InterruptedAnswer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.doc = Path(tmp.name)/"수첩.md"
        self.doc.write_text("안내\n비상 연락처는 내선 321입니다.", encoding="utf8")
        self.q = "비상 연락처가 무엇인가요?"
        self.base = offline_ask(self.q, [self.doc])
        self.assertEqual(self.base["excerpts"][0]["line"], 2)

    def probe(self, stage, mode, docs=True):
        requests = []
        def send(conn, method, path, *args):
            self.assertEqual((conn.host, conn.port), ("127.0.0.1", 11434))
            requests.append((method, path))
        def receive(conn):
            n = len(requests)
            response = http.client.HTTPResponse(Wire(wire(payload(n, docs), mode if stage == n else "normal")))
            response.begin()
            return response
        with patch.object(http.client.HTTPConnection, "request", send), \
             patch.object(http.client.HTTPConnection, "getresponse", receive):
            result = offline_ask(self.q, [self.doc] if docs else [], "demo")
            if docs:
                check = offline_ask(self.q, [self.doc], "demo", recheck=self.base["input_receipt"])
                self.assertEqual(check, dict(self.base, rechecked=True))
        print("MODEL_DROP", json.dumps(dict(stage=stage, mode=mode, docs=docs, requests=len(requests),
              status=result["status"], reason=result.get("reason"), calls=result["model_calls"])), flush=True)
        expected = stage if mode in ("short", "cut", "broken") else 3
        self.assertEqual(requests, [("GET","/api/tags"), ("POST","/api/generate"), ("GET","/api/tags")][:expected])
        self.assertEqual(result["model_calls"], int(expected >= 2))
        return result

    def test_partial(self):
        for stage, mode in [(1,"short"), (2,"short"), (3,"short"), (2,"cut"), (2,"broken")]:
            with self.subTest(stage=stage, mode=mode):
                result = self.probe(stage, mode)
                self.assertEqual(result["status"], "EXCERPTS")
                self.assertEqual(result["excerpts"], self.base["excerpts"])
                self.assertEqual(result["input_receipt"], self.base["input_receipt"])
                self.assertNotIn("answer", result)
                self.assertNotIn("sources", result)
                self.assertEqual(result["reason"], "truncated_response")

    def test_no_document(self):
        result = self.probe(2, "short", False)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(result["reason"], "truncated_response")
        self.assertNotIn("answer", result)

    def test_complete(self):
        for mode in ("normal", "chunked", "close"):
            result = self.probe(2, mode)
            self.assertEqual((result["status"], result["answer"], result["sources"]),
                             ("MODEL_DRAFT", "내선 321", [1]))

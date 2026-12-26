import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class ConversationBundle(unittest.TestCase):
    def test_conversation_zip(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-766b55e.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "2426e811ea2a8de61e1b748a747c5a5af542db83d8428bca755a430beb3f4f0a")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            root = Path(tmp)
            harness = r"""
import http.client, json, runpy, sys
first = "앞으로 이 대화에서 가상의 상자 이름은 노을이야. 이름만 답해."
follow = "그 상자 이름을 다시 말해 줘."
seen = []
gets = 0
def audit(event, args):
    if event.startswith("socket."):
        raise AssertionError(event)
sys.addaudithook(audit)
class Stub:
    status = 200
    def __init__(self, host, port, timeout):
        assert (host, port) == ("127.0.0.1", 11434)
    def request(self, method, path, body=None, headers=None):
        global gets
        if method == "GET":
            gets += 1
            assert path == "/api/tags"
            if gets == 6:
                raise ConnectionRefusedError()
            version = "b" if gets == 5 else "a"
            self.data = dict(models=[dict(name="demo:latest", digest=version*64, size=42,
                             details=dict(format="gguf", quantization_level="Q4"))])
        else:
            assert path == "/api/generate"
            payload = json.loads(body)
            assert payload["model"] == "demo:latest"
            user = json.loads(payload["prompt"].split("\n", 1)[1])
            seen.append(user)
            answer = "노을" if user["history"] or user["question"] == first else "모름"
            self.data = dict(model=payload["model"], done=True,
                             response=json.dumps(dict(answer=answer)))
    def getresponse(self):
        return self
    def read(self, count):
        return json.dumps(self.data).encode()
    def close(self):
        pass
http.client.HTTPConnection = Stub
try:
    runpy.run_path("axi.pyz", run_name="__main__")
finally:
    assert len(seen) == 4 and gets == 10
    assert seen[0] == {"history":[], "question":first}
    assert seen[1]["history"] == [{"role":"user","content":first}, {"role":"assistant","content":"노을"}]
    assert [x["content"] for x in seen[2]["history"]] == [first, "노을", follow, "노을"]
    assert seen[3] == {"history":[], "question":follow}
"""
            first = "앞으로 이 대화에서 가상의 상자 이름은 노을이야. 이름만 답해."
            follow = "그 상자 이름을 다시 말해 줘."
            lines = [first, follow, "모델 변경", "서버 중단", "x"*3000, follow,
                     "/clear", follow, "/exit", "종료 뒤 무시"]
            proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", harness,
                                  "chat", "--model", "demo"], input="\n".join(lines).encode(),
                                  cwd=tmp, capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, 3, proc.stderr)
            rows = [json.loads(line) for line in proc.stdout.splitlines()]
            self.assertEqual(len(rows), 8)
            self.assertEqual([r["reason"] for r in rows if r["status"] == "HOLD"],
                             ["model_changed", "unavailable", "question_limit"])
            self.assertEqual([r["prior_pairs"] for r in rows if "answer" in r], [0, 1, 2, 0])
            self.assertEqual(rows[6]["status"], "CLEARED")
            self.assertEqual(rows[-1]["answer"], "모름")
            self.assertFalse((root/".axi").exists())
            print("CHAT_ZIP", json.dumps(dict(mock=True, requests=4, held=3, after_clear=0,
                  socket_events=0, real_generation="NOT_RUN")), flush=True)

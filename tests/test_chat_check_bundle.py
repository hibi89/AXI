import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class CheckChatBundle(unittest.TestCase):
    def test_chat_check_zip(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-ecf9f31.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "74ee073480f20c30f2c432ff03bdc0f8eb55b2fe1d2b9de66e6abeabed8aa653")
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
mode = sys.argv.pop()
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
            if mode == "unavailable":
                raise ConnectionRefusedError()
            version = "b" if mode == "switch" and gets == 6 else "a"
            self.data = dict(models=[dict(name="demo:latest", digest=version*64, size=42,
                             details=dict(format="gguf", quantization_level="Q4"))])
        else:
            assert path == "/api/generate"
            payload = json.loads(body)
            assert payload["model"] == "demo:latest"
            user = json.loads(payload["prompt"].split("\n", 1)[1])
            seen.append(user)
            assert len(user["history"]) == [0,0,2,0,2][len(seen)-1]
            if len(seen) in (1,3,5):
                assert user["question"] == follow
            if len(seen) == 2:
                assert user["question"] == first
            if len(seen) == 4:
                assert user["question"] == "앞으로 이 대화에서 가상의 상자 이름은 바다야. 이름만 답해."
            context = user["history"][0]["content"] if user["history"] else user["question"]
            answer = next((name for name in ("노을", "바다") if name in context), "모름")
            if mode == "constant":
                answer = "노을"
            if mode == "blind":
                answer = "노을" if len(seen) == 1 else answer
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
    assert len(seen) == {"switch":2, "unavailable":0}.get(mode, 5)
"""
            rows = []
            for mode, count, reason in [("paired",4,None), ("constant",2,"control_inconclusive"),
                                        ("blind",4,"control_inconclusive"),
                                        ("switch",1,"model_pin_mismatch"), ("unavailable",0,"unavailable")]:
                proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", harness,
                                       "chat-check", "--model", "demo", mode], cwd=tmp,
                                      capture_output=True, timeout=30)
                self.assertEqual(proc.returncode, 0 if reason is None else 3, proc.stderr)
                report = json.loads(proc.stdout)
                self.assertEqual((report["correct"], report.get("reason")), (count,reason))
                self.assertEqual(report["total"], 4)
                self.assertEqual(report["status"], "HOLD" if reason else "PROBES_PASS")
                self.assertFalse((root/".axi").exists())
                self.assertTrue(all(r["prompt_tokens"] is None for r in report["rows"]))
                self.assertNotIn("노을", str(report))
                rows.append(dict(mode=mode, correct=count, calls=report["model_calls"],
                                 held=bool(reason), skipped=sum(r["status"] == "NOT_RUN"
                                                                for r in report["rows"])))
            print("PROBE_ZIP", json.dumps(dict(stub=True, trials=rows, real_model="NOT_RUN")), flush=True)

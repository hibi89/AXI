import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class OfflineKitBundle(unittest.TestCase):
    def test_kit_zip(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-1c5f2cf.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "2aeae9fa41a13845974bcf67fb289972e8770ea513b30ae165567648e7b71f7a")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            root = Path(tmp)
            harness = r"""
import http.client, json, runpy, sys
mode = sys.argv.pop()
gets = posts = 0
def audit(event, args):
    if event.startswith("socket."):
        raise AssertionError(event)
sys.addaudithook(audit)

class Stub:
    status = 200
    def __init__(self, host, port, timeout):
        assert (host, port) == ("127.0.0.1", 11434)
    def request(self, method, path, body=None, headers=None):
        global gets, posts
        if method == "GET":
            assert path == "/api/tags"
            gets += 1
            if mode == "absent":
                raise ConnectionRefusedError()
            version = "b" if mode == "switch" and gets >= 6 else "a"
            self.data = dict(models=[dict(name="demo:latest", digest=version*64, size=123,
                                         details=dict(format="gguf", quantization_level="Q4"))])
            return
        assert (method, path) == ("POST", "/api/generate")
        payload = json.loads(body)
        assert payload["model"] == "demo:latest"
        posts += 1
        if mode == "drop" and posts == 5:
            raise ConnectionResetError()
        user = json.loads(payload["prompt"].split("\n", 1)[1])
        if posts == 1:
            assert user["excerpts"] == [] and "사과" in user["question"]
        elif posts == 2:
            assert "7번 서랍" in user["excerpts"][0]["text"]
        else:
            assert len(user["history"]) == [0,0,2,0,2][posts-3]
        answer = ["5개", "7번 서랍", "모름", "노을", "노을", "바다", "바다"][posts-1]
        if mode == "blind" and posts == 3:
            answer = "노을"
        refs = [2 if mode == "wrong" else 1] if posts == 2 else []
        self.data = dict(done=True, model=payload["model"],
                         response=json.dumps(dict(answer=answer, sources=refs)))
    def getresponse(self):
        return self
    def read(self, count):
        return json.dumps(self.data).encode()
    def close(self):
        pass
if mode != "basic":
    http.client.HTTPConnection = Stub
try:
    runpy.run_path("axi.pyz", run_name="__main__")
finally:
    assert posts == {"basic":0,"absent":0,"switch":2,"drop":5}.get(mode,7)
    assert gets == {"basic":0,"absent":1,"switch":6,"drop":11}.get(mode,16)
"""
            evidence = {}
            before = set(root.rglob("*"))
            for mode, calls, reason in (("basic",0,None), ("ok",7,None), ("absent",0,"unavailable"),
                                        ("wrong",7,"answer_or_source_mismatch"),
                                        ("switch",2,"model_pin_mismatch"), ("drop",5,"unavailable"),
                                        ("blind",7,"control_inconclusive")):
                args = [] if mode=="basic" else ["--model", "demo"]
                proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", harness,
                                       "kit-check", *args, mode], cwd=tmp, capture_output=True, timeout=40)
                self.assertEqual(proc.returncode, 3 if reason else 0, proc.stderr)
                report = json.loads(proc.stdout)
                self.assertEqual(report["status"], "HOLD" if reason else
                                 "BASIC_ONLY" if mode=="basic" else "PROBES_PASS")
                self.assertEqual(report.get("reason"), reason)
                self.assertEqual(report["model_calls"], calls)
                self.assertEqual(report["network_isolation"], "NOT_VERIFIED")
                self.assertEqual(report["runtime"]["database"], "PASS")
                self.assertTrue(report["basic"])
                self.assertEqual(len(report["checks"]),5)
                self.assertEqual(sum(x["status"] == "NOT_RUN" for x in report["rows"].values()),7-calls)
                for word in ("서랍","노을","바다","사과"):
                    self.assertNotIn(word, str(report))
                self.assertEqual(set(root.rglob("*")), before)
                evidence[mode] = [report["status"], calls, report["generation_correct"],
                                  report["dialogue_correct"], report["control"], reason]
            print("KIT_ZIP", json.dumps(dict(runtime=report["runtime"], results=evidence,
                                            stub=True, real_model="NOT_RUN")), flush=True)

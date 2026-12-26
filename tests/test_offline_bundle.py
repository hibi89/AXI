import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class OfflineBundle(unittest.TestCase):
    def test_disconnected_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-da59b01.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "d3bac8d633aaa12f7e2885ba44d7658cf75dbed0a6b33f82779223431a985d88")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            root = Path(tmp)
            # Hook before importing any code from the archive. No external host is contacted.
            harness = """
import sys, runpy
def audit(event, args):
    if event in ('socket.getaddrinfo','socket.connect','socket.gethostbyname',
                 'socket.gethostbyaddr','socket.sendto','socket.getnameinfo','socket.bind'):
        addr = args[1] if event in ('socket.connect','socket.bind','socket.sendto') else args[0]
        host = addr[0] if isinstance(addr, tuple) else addr
        print('BLOCK', event, str(host), file=sys.stderr, flush=True)
        raise OSError('network off')
sys.addaudithook(audit)
runpy.run_path('axi.pyz', run_name='__main__')
"""
            attempts = []
            launches = []
            def cli(*args, code=0):
                result = subprocess.run([sys.executable, "-I", "-c", harness, *args],
                                        cwd=tmp, capture_output=True, timeout=30)
                launches.append(args[0])
                self.assertEqual(result.returncode, code, (args, result.stderr, result.stdout))
                attempts.extend(result.stderr.decode("ascii").splitlines())
                return json.loads(result.stdout)
            def automatic(run):
                events = cli("run", run, "--auto")["events"]
                self.assertEqual(events[-1]["state"], "COMPLETED")
                key = events[-1]["detail"]["artifact"]
                return json.loads((root/".axi/objects"/key).read_bytes())
            (root/"수첩.md").write_text("합성 문서\n예비 열쇠는 3번 서랍에 있습니다.\n", encoding="utf8")
            args = ("ask", "--text", "수첩.md", "--question", "예비 열쇠는 어디에 있나요?")
            hit = cli(*args)
            self.assertEqual(hit["status"], "EXCERPTS")
            self.assertEqual(hit["excerpts"][0]["line"], 2)
            self.assertIn("3번 서랍", hit["excerpts"][0]["text"])
            miss = cli("ask", "--text", "수첩.md", "--question", "주문 수량", "--model", "demo", code=3)
            self.assertEqual(miss["reason"], "no_matching_text")
            self.assertFalse((root/".axi").exists())
            settlement = automatic(cli("task", "submit", "--spec", "fixtures/settlement.json")["run_id"])
            self.assertEqual(settlement["total_cents"], 150)
            (root/"example.py").write_text("def demo(items=[]):\n    pass\n", encoding="utf8")
            review = automatic(cli("review-python", "example.py", "--synthetic")["run_id"])
            self.assertFalse(review["executed"])
            self.assertEqual(review["findings"], [dict(line=1, rule="mutable-default")])
            self.assertEqual(attempts, [])
            data = cli(*args, "--model", "demo")
            self.assertEqual(data["excerpts"], hit["excerpts"])
            self.assertEqual(data["reason"], "unavailable")
            held = cli("ask", "--model", "demo", "--question", "일정 정리", code=3)
            self.assertEqual(held["reason"], "unavailable")
            self.assertEqual(len(attempts), 2)
            self.assertTrue(all(x.endswith(" 127.0.0.1") for x in attempts))
            print("OFFLINE_COLD", json.dumps(dict(processes=len(launches), external=0, local=len(attempts),
                  settlement=settlement["total_cents"], review=review["findings"], line=2,
                  fallback=data["status"], no_model=held["status"])), flush=True)

            # A separate protocol stub exercises metadata + inference + metadata.
            simulated = """
import http.client, json
steps = []
class Stub:
    status = 200
    def __init__(self, host, port, timeout):
        assert (host, port) == ("127.0.0.1", 11434)
    def request(self, method, path, body=None, headers=None):
        steps.append((method, path))
        if method == "POST":
            payload = json.loads(body)
            assert payload["model"] == "demo:latest"
            assert "3번 서랍" in payload["prompt"] and "수첩.md" not in payload["prompt"]
            self.data = dict(model="demo:latest", done=True, response=json.dumps(dict(answer="3번 서랍", sources=[1])))
        else:
            self.data = dict(models=[dict(name="demo:latest", digest="a"*64, size=42,
                             details=dict(format="gguf", quantization_level="Q4"))])
    def getresponse(self):
        return self
    def read(self, count):
        return json.dumps(self.data).encode()
    def close(self):
        pass
http.client.HTTPConnection = Stub
try:
    runpy.run_path('axi.pyz', run_name='__main__')
finally:
    assert steps == [("GET", "/api/tags"), ("POST", "/api/generate"), ("GET", "/api/tags")]
"""
            harness = harness.split("runpy.run_path")[0] + simulated
            draft = cli(*args, "--model", "demo")
            self.assertEqual((draft["status"], draft["answer"], draft["sources"], draft["model_calls"]),
                             ("MODEL_DRAFT", "3번 서랍", [1], 1))
            self.assertEqual(len(attempts), 2)

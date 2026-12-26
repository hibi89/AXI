import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class ReadinessBundle(unittest.TestCase):
    def test_readiness_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-ab7a809.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "68e9a82f6791189d94adc34bff4c19fa8183c658b98bcef81d378d20f4fde244")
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
            basic = cli("offline-check")
            self.assertEqual((basic["status"], basic["model"], attempts), ("BASIC_ONLY", "NOT_RUN", []))
            self.assertEqual(len(basic["checks"]), 5)
            unavailable = cli("offline-check", "--model", "demo", code=3)
            self.assertEqual((unavailable["reason"], unavailable["basic"]), ("unavailable", True))
            self.assertEqual(len(attempts), 1)
            self.assertTrue(attempts[0].endswith(" 127.0.0.1"))
            self.assertFalse((root/".axi").exists())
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
            if "사과" in payload["prompt"]:
                response = dict(answer="5개", sources=[])
            else:
                assert "7번 서랍" in payload["prompt"] and "3번 서랍" in payload["prompt"]
                response = dict(answer="7번 서랍", sources=[1])
            self.data = dict(model="demo:latest", done=True, response=json.dumps(response))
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
    assert steps == [("GET", "/api/tags")] + [("GET", "/api/tags"), ("POST", "/api/generate"), ("GET", "/api/tags")] * 2
"""
            harness = harness.split("runpy.run_path")[0] + simulated
            simulated = cli("offline-check", "--model", "demo")
            self.assertEqual((simulated["status"], simulated["model_calls"]), ("PROBES_PASS", 2))
            self.assertEqual(len(attempts), 1)
            self.assertFalse((root/".axi").exists())
            print("READINESS_ZIP", json.dumps(dict(basic=basic, outage=unavailable["status"],
                  fallback=unavailable["basic"], loopback=len(attempts), mock=simulated["status"],
                  simulated_calls=simulated["model_calls"], real_generation="NOT_RUN")), flush=True)

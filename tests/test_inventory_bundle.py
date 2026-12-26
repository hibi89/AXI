import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class InventoryBundle(unittest.TestCase):
    def test_inventory_zip(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-2499ce2.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "191bd90cc5ee602ff6631ec3ebc7550f8953b9e905f0664623557fde1274e64a")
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
calls = []
def audit(event, args):
    if event.startswith("socket."):
        raise AssertionError(event)
sys.addaudithook(audit)

class Stub:
    status = 200
    def __init__(self, host, port, timeout):
        assert (host, port, timeout) == ("127.0.0.1", 11434, 5)
    def request(self, method, path, body=None, headers=None):
        calls.append((method, path, body))
        if mode == "offline":
            raise ConnectionRefusedError()
        if mode == "timeout":
            raise TimeoutError()
    def getresponse(self):
        return self
    def read(self, count):
        assert count == 1048577
        if mode == "invalid":
            return b"private"
        if mode == "large":
            return b"x"*count
        def row(name, **extra):
            return dict(dict(name=name, size=456, digest="b"*64,
                             details=dict(format="gguf", quantization_level="Q4")), **extra)
        rows = [row("z:q"), row("a:q"), row("dup:q"), row("dup:q"), {}, row("x:q", remote_host="private"),
                row("bad:q", size=-1), row("remote:cloud"), row("err:q", digest="private")]
        if mode == "reverse":
            rows.reverse()
        if mode == "empty":
            rows = []
        if mode == "excluded":
            rows = rows[2:]
        return json.dumps(dict(models=rows)).encode()
    def close(self):
        pass

http.client.HTTPConnection = Stub
try:
    runpy.run_path("axi.pyz", run_name="__main__")
finally:
    assert calls == [("GET", "/api/tags", None)]
"""
            before = set(root.rglob("*"))
            rows = {}
            for mode, reason in (("mixed", None), ("reverse", None), ("empty", "empty_inventory"),
                                 ("excluded", "no_local_candidates"), ("offline", "unavailable"),
                                 ("timeout", "timeout"), ("invalid", "invalid_inventory"),
                                 ("large", "inventory_too_large")):
                proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", harness,
                                       "local-models", mode], cwd=tmp, capture_output=True, timeout=30)
                self.assertEqual(proc.returncode, 3 if reason else 0, proc.stderr)
                self.assertNotIn(b"private", proc.stdout+proc.stderr)
                report = json.loads(proc.stdout)
                self.assertEqual(report.get("reason"), reason)
                self.assertEqual(report["generation"], "NOT_RUN")
                self.assertEqual(report["network_isolation"], "NOT_VERIFIED")
                self.assertEqual([x["pin"] for x in report["candidates"]],
                                 [] if reason else [name+"@sha256:"+"b"*64 for name in ("a:q", "z:q")])
                if not reason:
                    self.assertEqual(report["excluded"], 7)
                self.assertEqual(set(root.rglob("*")), before)
                rows[mode] = reason or len(report["candidates"])
            print("INVENTORY_ZIP", json.dumps(dict(stub=True, results=rows, gets=len(rows),
                                                  posts=0, real_model="NOT_RUN")), flush=True)

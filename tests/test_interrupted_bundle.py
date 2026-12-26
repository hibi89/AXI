"""Run the archived CLI in fresh interpreters against an ephemeral loopback responder."""
import hashlib
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path
from socketserver import TCPServer
import subprocess
import sys
import tempfile
from threading import Thread
import unittest
import zipfile

from test_interrupted_answer import payload, wire


DRIVER = """
import http.client, os, runpy, sys
port = int(sys.argv.pop(1))
def audit(event, args):
    if event == "socket.getaddrinfo" and args[:2] != ("127.0.0.1", port):
        os._exit(98)
    if event == "socket.connect" and args[1] != ("127.0.0.1", port):
        os._exit(97)
    if event in ("socket.sendto", "socket.bind", "subprocess.Popen", "os.system"):
        os._exit(96)
sys.addaudithook(audit)
connect = http.client.HTTPConnection.connect
def redirect(self):
    assert (self.host, self.port) == ("127.0.0.1", 11434)
    self.port = port
    connect(self)
http.client.HTTPConnection.connect = redirect
runpy.run_path("axi.pyz", run_name="__main__")
"""


class LocalResponse(BaseHTTPRequestHandler):
    def do_GET(self):
        self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.server.requests.append((self.command, self.path))
        stage = len(self.server.requests)
        mode = self.server.mode if stage == self.server.stage else "normal"
        self.wfile.write(wire(payload(stage, self.server.docs), mode))
        self.close_connection = True

    do_POST = do_GET


class InterruptedBundle(unittest.TestCase):
    def test_loopback_exit(self):
        archive = Path(__file__).resolve().parents[1]/"packaging"/"AXI-ccfabab.zip"
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), "427ad6915093953868d10c0aed805d5a29dc56aed7b8e750f93f6c4ab70b1c72")
        with tempfile.TemporaryDirectory() as tmp, TCPServer(("127.0.0.1", 0), LocalResponse) as server:
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                for path, checksum in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(path)).hexdigest(), checksum)
                z.extractall(tmp)
            (Path(tmp)/"수첩.md").write_text("안내\n비상 연락처는 내선 321입니다.", encoding="utf8")
            thread = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
            thread.start()
            def ask(stage=0, mode="normal", docs=True, recheck=None, code=0):
                server.requests, server.stage, server.mode, server.docs = [], stage, mode, docs
                args = ["ask", "--question", "비상 연락처가 무엇인가요?"]
                if docs:
                    args.extend(["--text", "수첩.md"])
                if stage or recheck:
                    args.extend(["--model", "demo"])
                if recheck:
                    args.extend(["--recheck", recheck])
                proc = subprocess.run([sys.executable,"-I","-X","utf8","-c",DRIVER,
                                       str(server.server_address[1]),*args], cwd=tmp,
                                      timeout=20, capture_output=True)
                self.assertEqual(proc.returncode, code, proc.stderr[-300:])
                n = 0 if recheck or not stage else stage if mode in ("short","cut","broken") else 3
                self.assertEqual(server.requests, [("GET","/api/tags"),("POST","/api/generate"),
                                                   ("GET","/api/tags")][:n])
                return json.loads(proc.stdout)
            try:
                base = ask()
                self.assertEqual(base["excerpts"][0]["line"], 2)
                receipt = base["input_receipt"]
                cases = [(1,"short"),(2,"short"),(3,"short"),(2,"cut"),(2,"broken")]
                for stage, mode in cases:
                    result = ask(stage, mode)
                    self.assertEqual(result, dict(base, reason="truncated_response", model_calls=int(stage>1)))
                    self.assertEqual(ask(recheck=receipt), dict(base, rechecked=True))
                held = ask(2,"short",docs=False,code=3)
                self.assertEqual(held, dict(status="HOLD", reason="truncated_response", excerpts=[], model_calls=1))
                for mode in ("normal","close","chunked"):
                    draft = ask(2,mode)
                    self.assertEqual(draft, dict(base, status="MODEL_DRAFT", answer="내선 321",
                                                 sources=[1], model_calls=1))
                print("DROP_ZIP", json.dumps(dict(excerpts=len(cases), rechecks=len(cases),
                      hold=1, recovered=3, processes=15)), flush=True)
            finally:
                server.shutdown()
                thread.join(5)

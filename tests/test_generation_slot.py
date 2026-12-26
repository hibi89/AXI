"""Synchronize independent clients on a synthetic loopback service, never a real model."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Event, Lock, Thread
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DRIVER = """
import http.client, json, sys
sys.path.insert(0, sys.argv[1])
from axi import model
connection = http.client.HTTPConnection
def local(host, port, **kwargs):
    assert (host, port) == ("127.0.0.1", 11434)
    return connection(host, int(sys.argv[2]), **kwargs)
http.client.HTTPConnection = local
if sys.argv[3] == "crash":
    import os
    with model._generation_slot():
        os._exit(17)
out = model.offline_ask("두 수를 더하세요", model="fixture")
print(json.dumps([out["status"],out.get("reason"),out["model_calls"]]))
"""


def unpack(case, folder, filename, checksum):
    path = ROOT/"packaging"/filename
    case.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), checksum)
    with zipfile.ZipFile(path) as z:
        for name, digest in json.loads(z.read("manifest.json")).items():
            case.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), digest)
        z.extractall(folder)
    return folder/"axi.pyz"


def compare(case, candidate=None):
    tmp = tempfile.TemporaryDirectory()
    case.addCleanup(tmp.cleanup)
    root = Path(tmp.name)
    old = unpack(case, root/"old", "AXI-ac705e8.zip",
                 "3a0d96e810f2bbe50466677949582066ad616f373ed9d4bb09280f039a2dcb28")
    new = unpack(case, root/"new", *candidate) if candidate else ROOT/"src"
    first, release, mutex = Event(), Event(), Lock()
    stats = {}

    class Service(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_json(self, data, code=200):
            raw = json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            assert self.path == "/api/tags"
            self.send_json({"models": [dict(name="fixture:latest", size=123, digest="b"*64,
                           details=dict(format="gguf", quantization_level="Q4"))]})

        def do_POST(self):
            assert self.path == "/api/generate"
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            with mutex:
                stats["calls"] += 1
                stats["live"] += 1
                stats["peak"] = max(stats["peak"], stats["live"])
                leader = stats["calls"] == 1
                fail = stats.get("fail")
            if leader:
                first.set()
                if not release.wait(45):
                    stats["expired"] = True
            with mutex:
                stats["live"] -= 1
            if fail:
                self.send_json({"error": "out of memory"}, 500)
            else:
                self.send_json(dict(model=request["model"], done=True,
                                    response=json.dumps(dict(answer="ok", sources=[]))))

    server = ThreadingHTTPServer(("127.0.0.1", 0), Service)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    case.addCleanup(server.server_close)
    case.addCleanup(thread.join, 5)
    case.addCleanup(server.shutdown)
    for name in ("첫 위치", "둘째 위치"):
        (root/name).mkdir()

    def start(target, where, mode="ask"):
        return subprocess.Popen([sys.executable, "-I", "-X", "utf8", "-c", DRIVER,
                                 str(target), str(server.server_port), mode], cwd=root/where,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def finish(proc, expected=0):
        try:
            out, err = proc.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            raise
        case.assertEqual(proc.returncode, expected, err[-500:])
        return json.loads(out) if expected == 0 else None

    ok = ["MODEL_DRAFT", None, 1]
    results = {}
    for label, target in (("baseline", old), ("candidate", new)):
        first.clear()
        release.clear()
        stats = dict(calls=0, live=0, peak=0)
        leader = start(target, "첫 위치")
        try:
            case.assertTrue(first.wait(15), "no first POST")
            second = finish(start(target, "둘째 위치"))
        finally:
            release.set()
            initial = finish(leader)
        case.assertEqual(initial, ok)
        case.assertNotIn("expired", stats)
        case.assertEqual(second, ok if label == "baseline" else ["HOLD", "model_busy", 0])
        expected = 2 if label == "baseline" else 1
        case.assertEqual((stats["calls"], stats["peak"], stats["live"]), (expected, expected, 0))
        results[label] = dict(**stats, second=second)
        retry = finish(start(target, "둘째 위치"))
        case.assertEqual(retry, ok)
        results[label]["retry"] = retry
    stats["fail"] = True
    error = finish(start(new, "첫 위치"))
    case.assertEqual(error, ["HOLD", "oom", 1])
    stats["fail"] = False
    case.assertEqual(finish(start(new, "둘째 위치")), ok)
    finish(start(new, "첫 위치", "crash"), 17)
    case.assertEqual(finish(start(new, "둘째 위치")), ok)
    case.assertEqual(stats["calls"], 5)
    print("SLOT_PAIR", json.dumps(dict(archive=bool(candidate), results=results,
          oom=error, after_error=True, after_exit=True)), flush=True)


class GenerationSlot(unittest.TestCase):
    def test_slot_source(self):
        compare(self)

    def test_thread_and_local_fallback(self):
        from concurrent.futures import ThreadPoolExecutor
        from unittest.mock import patch
        from axi import model
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"note.txt"
            path.write_text("예비 열쇠는 동쪽 서랍에 있다.", encoding="utf8")
            with patch.object(model, "local_model", side_effect=AssertionError("inventory")), \
                    ThreadPoolExecutor(max_workers=1) as pool, model._generation_slot():
                reply = pool.submit(model.Conversation("fixture").send, "질문").result(timeout=5)
                self.assertEqual(reply, dict(status="HOLD", reason="model_busy"))
                read = model.offline_ask("예비 열쇠", [str(path)], "fixture")
                self.assertEqual((read["status"], read["reason"], read["model_calls"]),
                                 ("EXCERPTS", "model_busy", 0))
                self.assertEqual(read["excerpts"][0]["line"], 1)
                local = model.offline_ask("예비 열쇠", [str(path)])
                self.assertEqual(local["excerpts"], read["excerpts"])
        with model._generation_slot():
            pass

    def test_unavailable_slot(self):
        from unittest.mock import patch
        from axi import model
        if sys.platform == "win32":
            hook = patch("ctypes.WinDLL")
        else:
            hook = patch("socket.socket", side_effect=OSError("simulated"))
        with hook as api, patch.object(model, "local_model", side_effect=AssertionError("inventory")):
            if sys.platform == "win32":
                api.return_value.CreateEventW.return_value = None
            answer = model.offline_ask("질문", model="fixture")
        self.assertEqual((answer["reason"], answer["model_calls"]), ("model_slot_unavailable", 0))

    def test_slot_archive(self):
        compare(self, ("AXI-7177d3b.zip", "0dbbcfca64772502f09324b77d8837936b612b334d142fe5434bf0d45275feb0"))

    def test_slot_node(self):
        from axi.model import _generation_slot
        from test_carry_recovery import DRIVER
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        unpack(self, root, "AXI-7177d3b.zip", "0dbbcfca64772502f09324b77d8837936b612b334d142fe5434bf0d45275feb0")

        def cli(*args):
            result = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", DRIVER, *args],
                                    cwd=root, capture_output=True, timeout=35)
            self.assertEqual(result.returncode, 0, result.stderr[-440:])
            return json.loads(result.stdout)

        def submit():
            return cli("task", "submit", "--spec", "fixtures/settlement.json")["run_id"]

        seed = submit()
        expected = cli("run", seed, "--auto")["events"][-1]["detail"]["artifact"]
        key = cli("experience", "extract", seed)["node"]
        cli("experience", "verify", key, "1")
        cli("experience", "promote", key, "1", "--reason", "synthetic")
        path = cli("node", "export", key)["file"]
        with _generation_slot():
            checks = cli("kit-check")
            self.assertEqual((checks["status"], checks["model_calls"]), ("BASIC_ONLY", 0))
            events = cli("node", "run", path, submit())["events"]
        decision = events[-2]["detail"]
        self.assertEqual((decision["route"], decision["model_calls"]), ("AXNODE", 0))
        self.assertEqual(events[-1]["detail"]["artifact"], expected)
        print("SLOT_NODE", json.dumps(dict(route=decision["route"], model_calls=0,
              basic=checks["status"], artifact=expected)), flush=True)

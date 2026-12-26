"""Exercise HTTP framing on an ephemeral loopback port. No inference engine involved."""
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import threading
import unittest
from unittest.mock import patch

from axi.backend import solve_settlement, compile_plan
from axi.diagnostic import synthetic
from axi.model import Ollama, ModelError


class Wire(unittest.TestCase):
    def test_local_inventory_then_plan(self):
        requests = []
        plan = compile_plan(synthetic()["case"])

        class Handler(BaseHTTPRequestHandler):
            def send_data(self, value):
                raw = json.dumps(value).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                requests.append(("GET", self.path))
                self.send_data(dict(models=[dict(name="probe:latest", size=123, digest="f"*64,
                                          details=dict(format="gguf", quantization_level="Q4"))]))

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                requests.append(("POST", self.path, body["model"], body["stream"]))
                self.send_data(dict(model=body["model"], done=True, response=json.dumps(plan), eval_count=4, prompt_eval_count=10))

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, args=(0.025,), daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)
        connection = http.client.HTTPConnection

        def redirect(host, port, timeout):
            self.assertEqual((host, port), ("127.0.0.1", 11434))
            return connection(host, server.server_port, timeout=timeout)

        with patch("axi.model.http.client.HTTPConnection", side_effect=redirect):
            with self.assertRaises(ModelError):
                Ollama("absent").generate("do not send")
            value, metrics = solve_settlement(synthetic(), Ollama("probe"))
        self.assertEqual(requests, [("GET", "/api/tags"), ("GET", "/api/tags"),
                                    ("POST", "/api/generate", "probe:latest", False), ("GET", "/api/tags")])
        self.assertTrue(metrics["usage"][0]["identity_verified"])
        self.assertEqual(value["total_cents"], 150)
        self.assertEqual(metrics["usage"][0]["eval_tokens"], 4)

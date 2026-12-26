import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class ComparisonBundle(unittest.TestCase):
    def test_packaged_comparison(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-f223acf.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "7fb184c91e9df65bde9c4b519164af487050746e6bbc808e3e8a213a3ba0d960")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            result = subprocess.run([sys.executable, "-I", "axi.pyz", "bench", "compare",
                                     "--suite", "backend40", "--mode", "model"],
                                    cwd=tmp, timeout=30, capture_output=True)
            self.assertEqual(result.returncode, 3, result.stderr)
            summary = json.loads(result.stdout)
            self.assertEqual(summary["counts"]["NOT_RUN"], 720)
            self.assertEqual(len(summary["paired_vs_B0"]), 5)
            for data in summary["paired_vs_B0"].values():
                self.assertEqual(data["missing"], 120)
                self.assertIsNone(data["savings"])
            script = """
import contextlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, "axi.pyz")
from axi.__main__ import main

def cli(*args, status=0):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        code = main(list(args))
    assert code == status, (code, out.getvalue())
    return json.loads(out.getvalue())

def submit():
    return cli("task", "submit", "--spec", "fixtures/cart.json")["run_id"]

def listing(char):
    return json.dumps(dict(models=[dict(name="probe:latest", digest=char*64,
        size=123, details=dict(format="gguf", quantization_level="Q4"))])).encode()

response = json.dumps(dict(model="probe:latest", done=True,
    response=Path("fixtures/cart-expression.json").read_text(encoding="utf8"))).encode()
with patch("axi.model.http.client.HTTPConnection") as connection:
    reply = connection.return_value.getresponse.return_value
    reply.status = 200
    reply.read.side_effect = [listing("a"), listing("b"), listing("a"), response,
                              listing("b"), listing("a"), response, listing("a")]
    pin = cli("doctor", "--model", "probe")["model_pin"]
    for code, calls in (("model_pin_mismatch", 0), ("model_changed", 1)):
        held = cli("run", submit(), "--auto", pin, status=3)["events"][-1]
        assert held["state"] == "HOLD" and held["detail"]["reason"] == "fallback_" + code
        assert held["detail"]["model_calls"] == calls and "artifact" not in held["detail"]
    events = cli("run", submit(), "--auto", pin)["events"]
    assert events[-2]["detail"]["usage"][0]["identity_verified"]
    assert events[-1]["state"] == "COMPLETED"
    print(json.dumps({"value": json.loads((Path(".axi/objects") / events[-1]["detail"]["artifact"]).read_bytes()),
                      "methods": [x.args[0] for x in connection.return_value.request.call_args_list]}))
"""
            data = json.loads(subprocess.check_output([sys.executable, "-I", "-c", script],
                                                      cwd=tmp, timeout=30))
            self.assertEqual(data["value"], {"value": 130})
            self.assertEqual(data["methods"], ["GET", "GET", "GET", "POST", "GET", "GET", "POST", "GET"])

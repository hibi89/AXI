import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class PinBundle(unittest.TestCase):
    def test_packaged_pin(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-48eb56f.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "e2e5234c0c0a1257c237f1651b21b65be7ad48d851608eef940a769834a06006")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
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

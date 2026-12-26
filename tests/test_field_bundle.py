import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class FieldBundle(unittest.TestCase):
    def test_fields(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-a03d73b.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "585cc67705a9640f9f63c0f1273c4c6b642b80b938aa57f0b070647e1465cc11")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(bundle) as z:
                self.assertIsNone(z.testzip())
                for name, sha in json.loads(z.read("manifest.json")).items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)
                z.extractall(tmp)
            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable, "-I", "axi.pyz", *args], cwd=tmp, timeout=30))
            def submit(spec):
                return cli("task", "submit", "--spec", spec)["run_id"]
            for name in ("frontend.table", "research.evidence", "qa.python", "workflow.events"):
                run = submit("fixtures/" + name + ".json")
                events = cli("run", run)["events"]
                final = events[-1]
                self.assertEqual(final["state"], "HOLD" if name == "research.evidence" else "COMPLETED")
                self.assertEqual(events[-2]["detail"]["model_calls"], 0)
                path = Path(tmp) / ".axi/objects" / final["detail"]["artifact"]
                result = json.loads(path.read_bytes())
                if name == "frontend.table":
                    saved = cli("export-table", "--run", run)
                    contents = (Path(tmp) / saved["file"]).read_bytes()
                    self.assertEqual(hashlib.sha256(contents).hexdigest(), saved["sha256"])
                    self.assertEqual(contents.decode(), result["html"])
                    self.assertIn(b"&lt;script&gt;", contents)
                elif name == "qa.python":
                    self.assertFalse(result["executed"])
                    self.assertEqual(len(result["findings"]), 2)
                elif name == "research.evidence":
                    self.assertEqual(result["disputed"], ["units"])
                    self.assertFalse(result["online_verified"])
                else:
                    self.assertEqual(result["states"], {"A": "done"})
                    self.assertEqual(result["duplicates"], 1)

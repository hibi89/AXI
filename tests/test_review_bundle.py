import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class ReviewBundle(unittest.TestCase):
    def test_review_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-8e89a86.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "9238f3f6250064ae94ac1e6ace779a066ba59cba4e0a7aeecd537d38c98dc51f")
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
            root = Path(tmp)
            program = root / "sample.py"
            program.write_text("""from pathlib import Path
Path('unexpected').touch()
def check(items=[]):
    try:
        assert (items, 0)
    except:
        return {'x': 1, 'x': 2}
    return items is 0
""", encoding="utf8")
            refused = subprocess.run([sys.executable, "-I", "axi.pyz", "review-python", "sample.py"],
                                     cwd=tmp, timeout=30, capture_output=True)
            self.assertEqual(refused.returncode, 2)
            self.assertFalse((root / ".axi").exists())
            run = cli("review-python", "sample.py", "--synthetic")["run_id"]
            trace = cli("run", run, "--auto")["events"]
            self.assertEqual(trace[-1]["state"], "COMPLETED")
            self.assertEqual(trace[-2]["detail"]["model_calls"], 0)
            result = json.loads((root / ".axi/objects" / trace[-1]["detail"]["artifact"]).read_bytes())
            rules = [entry["rule"] for entry in result["findings"]]
            self.assertEqual(rules, ["mutable-default", "assert-tuple", "bare-except",
                                     "duplicate-key", "identity-literal"])
            page = cli("export-table", "--run", run)
            html = (root / page["file"]).read_bytes()
            self.assertEqual(hashlib.sha256(html).hexdigest(), page["sha256"])
            self.assertEqual(page["rows"], 5)
            self.assertNotIn(b"unexpected", html)
            self.assertFalse((root / "unexpected").exists())
            table = submit("fixtures/frontend.table.json")
            cli("run", table, "--auto")
            saved = cli("export-table", "--run", table)
            self.assertIn("&lt;script&gt;", (root / saved["file"]).read_text(encoding="utf8"))
            self.assertEqual(cli("audit")["status"], "CLEAN")
            print("REVIEW_ZIP", json.dumps(dict(rules=rules, rows=page["rows"],
                  source_effect=False, audit="CLEAN", html=page["sha256"])), flush=True)

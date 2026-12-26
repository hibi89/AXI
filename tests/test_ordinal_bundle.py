import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_carry_recovery import DRIVER
from test_document_ordinal import make_docs, QUESTION


class OrdinalBundle(unittest.TestCase):
    def test_rank_vs_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = make_docs(root)
            results = []
            for version, sha in (("ccfabab", "427ad6915093953868d10c0aed805d5a29dc56aed7b8e750f93f6c4ab70b1c72"),
                                 ("fd66b97", "8812313b9bbee97330816785a508ac995ef65d9afe138b511e74516984e0921c")):
                folder = root/version
                archive = Path(__file__).resolve().parents[1]/"packaging"/f"AXI-{version}.zip"
                self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), sha)
                with zipfile.ZipFile(archive) as z:
                    self.assertIsNone(z.testzip())
                    for name, checksum in json.loads(z.read("manifest.json")).items():
                        self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), checksum)
                    z.extractall(folder)

                def ask(files, *options, code=0):
                    args = [token for path in files for token in ("--text", str(path))]
                    proc = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", DRIVER,
                                           "ask", "--question", QUESTION, *args, *options],
                                          cwd=folder, capture_output=True, timeout=20)
                    self.assertEqual(proc.returncode, code, proc.stderr[-300:])
                    self.assertNotIn(b"private-", proc.stdout+proc.stderr)
                    return json.loads(proc.stdout)

                result = ask(docs)
                self.assertEqual((result["status"], result["model_calls"]), ("EXCERPTS",0))
                results.append(result)
            old, current = results
            before, after = old["excerpts"], current["excerpts"]
            self.assertEqual(len(before),2)
            locations = lambda rows: {(r.get("document"), r["file"], r["line"], r["column"]) for r in rows}
            self.assertEqual((len(locations(before)),len(locations(after))), (1,2))
            self.assertEqual([r["document"] for r in after], [2,1])
            self.assertEqual([r["id"] for r in after], [1,2])
            self.assertEqual([{k:v for k,v in r.items() if k!="document"} for r in after],before)
            proof = old["input_receipt"]
            self.assertEqual(proof,current["input_receipt"])
            self.assertEqual(ask(docs,"--model","demo","--recheck",proof),dict(current,rechecked=True))
            held = ask(docs[::-1],"--recheck",proof,code=3)
            self.assertEqual(held["reason"], "inputs_changed")
            self.assertEqual(held["excerpts"], [])
            new = ask(docs[::-1])
            self.assertEqual([r["document"] for r in new["excerpts"]], [1,2])
            self.assertEqual([r["text"] for r in new["excerpts"]], [r["text"] for r in after])
            print("ORDINAL_ZIP",json.dumps(dict(locations=[len(locations(before)),len(locations(after))],
                  receipt=True, reversed=held["reason"], processes=5)),flush=True)

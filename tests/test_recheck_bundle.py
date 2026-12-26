import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


class RecheckBundle(unittest.TestCase):
    def test_recheck_bundle(self):
        bundle = Path(__file__).resolve().parents[1] / "packaging" / "AXI-69a696f.zip"
        self.assertEqual(hashlib.sha256(bundle.read_bytes()).hexdigest(),
                         "a18fa6940b8c8cc9830181d5d9ff73ba6558fc86e5b215565cc9d018be356edd")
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
            q = "회의실 1 예약 시간"
            paths = ["a/수첩.md", "b/수첩.md"]
            for i, (filename, value) in enumerate(zip(paths, ["11시", "09시"]), 1):
                doc = root / filename
                doc.parent.mkdir()
                doc.write_text(f"회의실 {i} 예약 시간: {value}", encoding="utf8")
            def query(question, files, proof=None, code=0):
                options = [arg for path in files for arg in ("--text", path)]
                if proof is not None:
                    options.extend(["--recheck", proof, "--model", "demo"])
                return cli("ask", "--question", question, *options, code=code)
            first = query(q, paths)
            self.assertEqual(first["answer"], "11시")
            receipt = first["input_receipt"]
            def same(files):
                value = query(q, files, receipt)
                self.assertTrue(value["rechecked"])
                self.assertEqual(value["answer"], "11시")
            def changed(question, files):
                result = query(question, files, receipt, 3)
                self.assertEqual(result, dict(status="HOLD", reason="inputs_changed", excerpts=[], model_calls=0))
            same(paths)
            a, b = (root / p for p in paths)
            one, two = a.read_bytes(), b.read_bytes()
            a.write_text(q+": 13시", encoding="utf8")
            changed(q, paths)
            updated = query(q, paths)
            self.assertEqual(updated["answer"], "13시")
            self.assertNotEqual(updated["input_receipt"], receipt)
            a.write_bytes(one)
            b.write_bytes(two+b" ")
            changed(q, paths)
            b.write_bytes(two)
            changed(q, paths[:1])
            changed(q, paths[::-1])
            changed("회의실 2 예약 시간", paths)
            (root / "다른 폴더").mkdir()
            moved = ["다른 폴더/new.txt", "다른 폴더/second.md"]
            for path, data in zip(moved, (one, two)):
                (root / path).write_bytes(data)
            same(moved)
            same(paths)
            self.assertFalse((root/".axi").exists())
            self.assertEqual(attempts, [])
            print("RECHECK_ZIP", json.dumps(dict(processes=len(launches), initial=first["answer"],
                  updated=updated["answer"], matched=3, held=5, socket_events=len(attempts),
                  ledger=False)), flush=True)

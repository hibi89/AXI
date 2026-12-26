"""End-to-end discovery through a separate interpreter and the actual Windows controls."""
from pathlib import Path
import runpy
import sys
import unittest

study = runpy.run_path(str(Path(__file__).resolve().parents[1]/"ci/discovery.py"))


def check(case,archive=None,mode="current"):
    rows = study["run"](archive,mode)
    case.assertEqual(len(rows),17)
    case.assertTrue(all(r["observed"]==r["expected"] for r in rows))
    print("LOOKUP_OK",mode,len(rows),flush=True)


class Discovery(unittest.TestCase):
    def test_bilingual_aliases(self):
        check(self)

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_explicit_choice(self):
        check(self,mode="window")

    def test_archive_discovery(self):
        check(self,("AXI-181474f.zip","9977445dc6a4d5c35fc1e669371b297a53fe1445d8d8435d1acc4cac1d378240"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_archive_choice(self):
        check(self,("AXI-181474f.zip","9977445dc6a4d5c35fc1e669371b297a53fe1445d8d8435d1acc4cac1d378240"),mode="window")

    def test_zip_discovery_cli(self):
        import json
        import subprocess
        import tempfile
        import zipfile
        import hashlib
        source = Path(__file__).resolve().parents[1]/"packaging"/"AXI-181474f.zip"
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),"9977445dc6a4d5c35fc1e669371b297a53fe1445d8d8435d1acc4cac1d378240")
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(source) as bundle:
                bundle.extractall(tmp)
            def cli(*args):
                result = subprocess.run([sys.executable,"-I","-X","utf8","axi.pyz",*args],
                                        cwd=tmp,capture_output=True,timeout=30)
                self.assertEqual(result.returncode,0,result.stderr[-540:])
                return json.loads(result.stdout)
            task = json.loads(Path(tmp,"fixtures/cart.json").read_bytes())
            pairs = [[dict(prices=xs,discount=k),y] for xs,k,y in
                     [([12,8],3,17),([1],4,0),([9,5,1],3,12)]]
            task["case"] = pairs[0][0]
            Path(tmp,"pairs.json").write_text(json.dumps(pairs),encoding="utf8")
            Path(tmp,"task.json").write_text(json.dumps(task),encoding="utf8")
            args = ["experience","induce","--spec","task.json","--examples","pairs.json"]
            self.assertEqual(cli("experience","discover","초안")["status"],"NO_MATCH")
            for expected in ("FOUND","CHOOSE"):
                proof = cli(*args)["evidence"]
                self.assertEqual(cli(*args,"--approve",proof)["status"],"DRAFT")
                view = cli("experience","discover","백엔드 prices 초안")
                self.assertEqual(view["status"],expected)
                self.assertTrue(all("plan" not in r and r["status"]=="draft" for r in view["candidates"]))

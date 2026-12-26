"""Compare production queries with every earlier path, including the additional seed."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_generation_slot import ROOT,unpack


EXPECTED = ["569b91dba84e40655778ffb00e0fae81e99fddddb15c8768c214086b0fe5f934","1b49b8251e46c0aff0e376fb5d938f6c1a679f95d60e39e8ed6ba4d82bd6cb9d","86bff422b400c9b3970bee0eb8c26c3ad1c44e6e36502ea93c4283a4fa47b911"]

DRIVER = """
import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import question_diversity as reference
sys.addaudithook(reference.study.offline)
sys.path.insert(0,sys.argv[2])
from axi import model,transform
assert str(transform.__file__).startswith(sys.argv[2])
model.Ollama.generate=lambda *a,**kw:sys.exit(97)
# Run the native code, never the proposed method in the trial script.
reference.varied=lambda *a:sys.exit(96)
results=list(reference.evaluate(transform))
assert not Path(".axi").exists()
print(json.dumps(results))
"""


def exercise(case,archive=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        target = ROOT/"src"
        if archive:
            target = unpack(case,root,*archive)
        else:
            (root/"fixtures").mkdir()
            shutil.copyfile(ROOT/"fixtures/cart.json",root/"fixtures/cart.json")
        p = subprocess.run([sys.executable,"-I","-B","-c",DRIVER,str(ROOT/"ci"),str(target)],
                           cwd=root,capture_output=True,timeout=90)
        case.assertEqual(p.returncode,0,p.stderr[-850:])
        outcomes = json.loads(p.stdout)
        case.assertEqual([x["digest"] for x in outcomes],EXPECTED)
        case.assertEqual([x["cost"] for x in outcomes],[47,159,145])
        case.assertEqual([len(x["rows"]) for x in outcomes],[72,288,288])
        for x in outcomes:
            case.assertLessEqual(max(x.pop("rows")),2)
            print("NATIVE_QUESTIONS",json.dumps(dict(x,archive=bool(archive))),flush=True)


class NativeQuestions(unittest.TestCase):
    def test_native_questions(self):
        exercise(self)

    def test_native_bundle(self):
        exercise(self,("AXI-8a94dc4.zip","809bafcb52ab93e11f7e46f00eec11c0a91aedead5f1956003b702b2d5390b8d"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_diverse_window(self):
        from test_question_cost import screen
        screen(self,("AXI-8a94dc4.zip","809bafcb52ab93e11f7e46f00eec11c0a91aedead5f1956003b702b2d5390b8d"))

    def test_menu_bundle(self):
        exercise(self,("AXI-caa863f.zip","083920ce83a5a514378a47d428643a3a3487d3b7f4e3e6d07fa21876103a8482"))

    @unittest.skipUnless(sys.platform=="win32","Windows desktop")
    def test_fixed_menu_window(self):
        from test_question_cost import screen
        screen(self,("AXI-caa863f.zip","083920ce83a5a514378a47d428643a3a3487d3b7f4e3e6d07fa21876103a8482"))

    def test_fixed_menu_gpu(self):
        from test_gpu_observation import exercise as gpu
        gpu(self,("AXI-caa863f.zip","083920ce83a5a514378a47d428643a3a3487d3b7f4e3e6d07fa21876103a8482"))

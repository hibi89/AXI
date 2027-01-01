"""Offline public API and process boundary tests."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from axi.zero import EXAMPLES, answer, explain, verify_answer


class EntryTests(unittest.TestCase):
    def test_no_model(self):
        with patch("socket.socket",side_effect=AssertionError("network use")):
            r=answer(EXAMPLES[0],[8,8,8])
            self.assertEqual(r["value"],5)
            self.assertTrue(r["audit"]["shared_error"])
            self.assertEqual(r["audit"]["model"],"off")
            self.assertIn("6세트",explain(r))
            self.assertTrue(verify_answer(EXAMPLES[0],r))
            self.assertFalse(verify_answer(EXAMPLES[0].replace("8개","9개"),r))
            r["proof"]["required"]+=1
            self.assertFalse(verify_answer(EXAMPLES[0],r))

    def test_model_advisory(self):
        class Local:
            def __init__(self,value):
                self.value=value
            def generate(self,prompt):
                if self.value is None:
                    raise TimeoutError()
                return self.value
        for v,mode in ((None,"unavailable"),({"value":1},"received"),
                       ({"value":True},"invalid"),({"instruction":"run"},"invalid")):
            r=answer(EXAMPLES[1],model=Local(v))
            self.assertEqual(r["audit"]["model"],mode)
            self.assertEqual(r["value"],4)
            self.assertTrue(verify_answer(EXAMPLES[1],r))

    def test_cli(self):
        root=Path(__file__).resolve().parents[1]
        command=[sys.executable,"-I","-B","-X","utf8","-c",
                 f"import sys;sys.path.insert(0,{str(root/'src')!r});"
                 "from axi.__main__ import main;sys.exit(main())","zero","--json"]
        with TemporaryDirectory() as tmp:
            for text,code in [(q,0) for q in EXAMPLES]+[("그냥 계산해",3)]:
                proc=subprocess.run(command,cwd=tmp,input=text,capture_output=True,
                                    encoding="utf8",timeout=20)
                self.assertEqual(proc.returncode,code,proc.stderr)
                r=json.loads(proc.stdout)
                if not code:
                    self.assertTrue(verify_answer(text,r))
                else:
                    self.assertNotIn("value",r)
                self.assertFalse(list(Path(tmp).iterdir()))

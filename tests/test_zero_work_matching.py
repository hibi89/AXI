"""Regression of grounded one-to-one matching, ambiguity and contradictory policies."""
from copy import deepcopy
from pathlib import Path
import sys,unittest,itertools
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"ci")]
from axi.zero_work import answer,verify,explain
from zero_match_cases import SAMPLES,UNSURE,UNSUPPORTED


class Model:
    def __init__(self,data):
        self.data=data
        self.calls=[]

    def generate(self,msg):
        self.calls.append(msg)
        return self.data


class TestAssignments(unittest.TestCase):
    def test_portable_grammar(self):
        import re
        from axi.zero_match_read import language
        for name,pattern in language().items():
            if name=="rules":
                for op,line in pattern:
                    re.compile(line.replace("@","(sample)"))
            else:
                re.compile(pattern)

    def test_all_named_examples(self):
        for text,expected in SAMPLES:
            with self.subTest(q=text):
                got=answer(text)
                self.assertEqual(got.get("value"),expected,got)
                self.assertEqual(got["audit"]["graph"]["size"],1)
                self.assertTrue(verify(text,None,got))
                self.assertIn("반례",explain(got))
                self.assertTrue(verify(text,None,answer(text,draft={"pairs":expected})))

    def test_alternatives_and_impossibility(self):
        for j,q in enumerate(UNSURE):
            with self.subTest(q=q):
                r=answer(q)
                self.assertEqual(r.get("reason"),"multiple" if j<2 else "impossible",r)
                self.assertTrue(verify(q,None,r))
                a=r["audit"]
                if j<2:
                    self.assertEqual(sum(o["remaining"] for o in a["ask"]),a["remaining"])
                    self.assertEqual(len(a["examples"]),2)
                else:
                    deficit=a["graph"]["deficit"]
                    self.assertLess(len(deficit["choices"]),len(deficit["slots"]))
                    self.assertTrue(a["conflict"])
        r=answer(UNSURE[-1])
        self.assertEqual(r["audit"]["graph"]["deficit"],dict(slots=["A","B","C"],choices=["X","Y"]))

    def test_challenge_every_model_assignment(self):
        q,want=SAMPLES[0]
        for v in itertools.permutations(want.values()):
            slots=dict(zip(want,v))
            fake=Model({"pairs":slots})
            out=answer(q,model=fake)
            self.assertEqual(len(fake.calls),1)
            self.assertEqual(out["value"],want)
            self.assertEqual(out["audit"]["decision"],"consistent" if want==slots else "refuted")
            self.assertTrue(verify(q,None,out))
            self.assertEqual(answer(q,compare=", ".join(f"{k}={v}" for k,v in slots.items()))["value"],want)
        for fake in ({},{"pairs":{"단비":"진행"}},{"pairs":dict.fromkeys(want,"진행")},{"pairs":5}):
            got=answer(q,draft=fake)
            self.assertEqual(got["audit"]["decision"],"invalid")
            self.assertEqual(got["value"],want)
            self.assertTrue(verify(q,None,got,draft=fake))
        self.assertEqual(answer(q,compare="단비=조명, 단비=진행")["reason"],"candidate")

    def test_untrusted_and_altered(self):
        for q in UNSUPPORTED:
            with self.subTest(q=q):
                got=answer(q,draft={"pairs":{"A":"C","B":"D"}})
                self.assertEqual(got["status"],"HOLD",got)
                self.assertNotIn("value",got)
        q,want=SAMPLES[0]
        r=answer(q)
        for field in ("value","items","roles","slots","facts","audit"):
            changed=deepcopy(r)
            changed[field]={}
            self.assertFalse(verify(q,None,changed))
        r["audit"]["graph"]["size"]=3
        self.assertFalse(verify(q,None,r))


if __name__=="__main__":
    unittest.main()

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

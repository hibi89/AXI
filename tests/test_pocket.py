"""Keep Pocket identical across checkouts, ZIP and standalone inspection."""
import hashlib
import unittest
from test_generation_slot import ROOT

DIGEST="913e8fa1c53910a96512bd1569043f2373cbaad693eb102a9ee0d8e5713db580"


class Pocket(unittest.TestCase):
    def test_pocket_bytes(self):
        data=(ROOT/"packaging/AXI-Pocket.html").read_text(encoding="utf8").encode()
        self.assertEqual(hashlib.sha256(data).hexdigest(),DIGEST)
        self.assertIn(b"connect-src 'none'",data)

    def test_pocket_in_zip(self):
        import zipfile
        with zipfile.ZipFile(ROOT/"packaging/AXI-3c7ee2b.zip") as z:
            self.assertEqual(hashlib.sha256(z.read("AXI-Pocket.html")).hexdigest(),DIGEST)

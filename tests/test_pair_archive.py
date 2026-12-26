"""Repeat the full split-workspace exercise from the distribution."""
import hashlib
import unittest

from test_snapshot_pair import ROOT, exercise


class CompareArchive(unittest.TestCase):
    def test_pair_archive(self):
        archive = ROOT/"packaging"/"AXI-df42144.zip"
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),
                         "2ce0ce8c116bc0ffdee317f4f061489b8efab1c2744d01f0efe3bbfbe9f707f0")
        exercise(self, archive)

    def test_pair_desktop_archive(self):
        archive = ROOT/"packaging"/"AXI-ac705e8.zip"
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),
                         "3a0d96e810f2bbe50466677949582066ad616f373ed9d4bb09280f039a2dcb28")
        exercise(self, archive, desktop=True)

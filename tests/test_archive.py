import hashlib
import json
import unittest
import zipfile
from pathlib import Path


class ArchivedBundle(unittest.TestCase):
    def test_d8f60e0(self):
        archive = Path(__file__).resolve().parents[1] / "packaging" / "AXI-d8f60e0.zip"
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),
                         "025d96a68e0a2263f2709bcef3c113289b122595fe8aaf3c831930c9bef4f6bf")
        with zipfile.ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            for name, sha in json.loads(z.read("manifest.json")).items():
                self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), sha)

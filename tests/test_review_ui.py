import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.domains import submit_review
from axi.__main__ import automatic
from axi.transfer import export_table


class ReviewFlow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        self.path = Path("example.py")
        self.path.write_text("raise RuntimeError('SOURCE_SENTINEL')\nassert (item, 0)", encoding="utf-8-sig")

    def test_bound_export(self):
        run = submit_review(self.path)
        self.path.write_text("pass", encoding="utf8")
        last = automatic(run)["events"][-1]
        page = Path(export_table(run)["file"]).read_text(encoding="utf8")
        self.assertIn("assert-tuple", page)
        self.assertNotIn("SOURCE_SENTINEL", page)
        (Path(".axi/objects") / last["detail"]["artifact"]).write_bytes(b"{}")
        with self.assertRaises(ValueError):
            export_table(run)

    def test_large(self):
        self.path.write_text("assert (a,)\n" * 201, encoding="utf8")
        run = submit_review(self.path)
        self.assertEqual(automatic(run)["events"][-1]["state"], "COMPLETED")
        with self.assertRaisesRegex(ValueError, "review table limit"):
            export_table(run)
        self.path.write_text("x" * 12001, encoding="utf8")
        with self.assertRaises(ValueError):
            submit_review(self.path)

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_desktop(self):
        from axi.ui import Desk, tk
        from desktop_support import desktop_window
        window = desktop_window(self, tk)
        desk = Desk(window)
        self.addCleanup(desk.worker.shutdown)
        with patch("axi.ui.filedialog.askopenfilename", return_value=str(self.path)), \
                patch("axi.ui.messagebox.askyesno", side_effect=[False, True]):
            desk.queue_review()
            self.assertFalse(desk.queue.get_children())
            desk.queue_review()
        automatic(desk.selected())
        desk.export_table()
        result = json.loads(desk.view.get("1.0", "end"))
        self.assertEqual(result["rows"], 1)
        self.assertIn("assert-tuple", Path(result["file"]).read_text(encoding="utf8"))

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_desktop_lifetime(self):
        import gc
        import weakref
        from concurrent.futures import ThreadPoolExecutor
        from desktop_support import desktop_window
        from axi.ui import Desk, tk

        def cycle(case):
            window = desktop_window(case, tk)
            desk = Desk(window)
            case.addCleanup(desk.worker.shutdown)
            return weakref.ref(window), weakref.ref(desk)

        with ThreadPoolExecutor(max_workers=1) as pool:
            for _ in range(5):
                case = unittest.TestCase()
                refs = cycle(case)
                self.assertTrue(case.doCleanups())
                self.assertTrue(all(ref() is None for ref in refs))
                pool.submit(gc.collect).result(timeout=10)

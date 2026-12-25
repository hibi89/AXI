import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from axi.storage import report, submit, transition
from axi.task import parse

SPEC = Path(__file__).resolve().parents[1] / "fixtures" / "settlement.json"


class DeskTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)

    def test_cancel(self):
        run = submit(parse(SPEC.read_bytes()))
        for state in ("PAUSED", "QUEUED", "CANCELLED"):
            transition(run, state)
            self.assertEqual(report(run)["events"][-1]["state"], state)
        with self.assertRaises(ValueError):
            transition(run, "QUEUED")

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_native_flow(self):
        from axi.ui import Desk, tk
        window = tk.Tk()
        self.addCleanup(window.destroy)
        desk = Desk(window)
        with patch("axi.ui.filedialog.askopenfilename", return_value=str(SPEC)):
            desk.buttons["명세 열기"].invoke()
        window.update()
        run = desk.selected()
        for button, state in [("대기 보류", "PAUSED"), ("대기 복귀", "QUEUED"), ("실행", "COMPLETED")]:
            desk.buttons[button].invoke()
            window.update()
            self.assertEqual(report(run)["events"][-1]["state"], state)
        desk.buttons["결과"].invoke()
        window.update()
        self.assertIn('"total_cents": 150', desk.view.get("1.0", "end"))

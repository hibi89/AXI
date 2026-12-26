import os
import time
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
        for button, state in [("일시정지", "PAUSED"), ("계속", "QUEUED"), ("실행", "COMPLETED")]:
            desk.buttons[button].invoke()
            self.pump(window, lambda: desk.pending is None)
            self.assertEqual(report(run)["events"][-1]["state"], state)
        desk.buttons["결과"].invoke()
        window.update()
        self.assertIn('"total_cents": 150', desk.view.get("1.0", "end"))

    def pump(self, window, predicate):
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            window.update()
            if predicate():
                return
            time.sleep(0.02)
        self.fail("desktop control timeout")

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_native_inflight_cancel(self):
        from threading import Event
        from axi.ui import Desk, tk
        from axi.__main__ import solve
        entered, release = Event(), Event()
        def slow(task, model):
            entered.set()
            if not release.wait(12):
                raise TimeoutError()
            return solve(task, model)
        window = tk.Tk()
        self.addCleanup(window.destroy)
        desk = Desk(window)
        run = submit(parse(SPEC.read_bytes()))
        desk.refresh(run)
        try:
            with patch("axi.ui.solve", slow):
                desk.buttons["실행"].invoke()
                self.pump(window, entered.is_set)
                self.assertTrue(desk.buttons["실행"].instate(["disabled"]))
                desk.buttons["일시정지"].invoke()
                release.set()
                self.pump(window, lambda: report(run)["events"][-1]["state"] == "SUSPENDED")
                desk.buttons["취소"].invoke()
                self.pump(window, lambda: desk.pending is None)
                self.assertEqual(report(run)["events"][-1]["state"], "CANCELLED")
                self.assertFalse(Path(".axi/objects").exists())
        finally:
            release.set()
            if report(run)["events"][-1]["state"] in ("SUSPENDED", "PAUSE_REQUESTED"):
                desk.change("cancel")
            desk.worker.shutdown(wait=True)

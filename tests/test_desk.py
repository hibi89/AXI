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
        from desktop_support import desktop_window
        window = desktop_window(self, tk)
        desk = Desk(window)
        with patch("axi.ui.filedialog.askopenfilename", return_value=str(SPEC)):
            desk.buttons["명세 열기"].invoke()
        window.update()
        run = desk.selected()
        desk.model.insert(0, "absent")
        for button, state in [("일시정지", "PAUSED"), ("계속", "QUEUED"), ("실행", "COMPLETED")]:
            desk.buttons[button].invoke()
            self.pump(window, lambda: desk.pending is None)
            self.assertEqual(report(run)["events"][-1]["state"], state)
        self.assertEqual(report(run)["events"][-2]["detail"]["selection_reason"], "settlement_rule")
        desk.buttons["결과"].invoke()
        window.update()
        self.assertIn('"total_cents": 150', desk.view.get("1.0", "end"))

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_save_table(self):
        from axi.ui import Desk, tk
        from desktop_support import desktop_window
        window = desktop_window(self, tk)
        desk = Desk(window)
        path = SPEC.with_name("frontend.table.json")
        with patch("axi.ui.filedialog.askopenfilename", return_value=str(path)):
            desk.buttons["명세 열기"].invoke()
        window.update()
        desk.buttons["실행"].invoke()
        self.pump(window, lambda: desk.pending is None)
        desk.buttons["표 저장"].invoke()
        saved, = Path(".axi/exports").glob("*.html")
        self.assertIn("&lt;script&gt;", saved.read_text(encoding="utf8"))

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
        from desktop_support import desktop_window
        window = desktop_window(self, tk)
        desk = Desk(window)
        run = submit(parse(SPEC.read_bytes()))
        desk.refresh(run)
        try:
            with patch("axi.ui.solve", slow):
                desk.auto.set(False)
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

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_cart_lifecycle(self):
        from axi.ui import Desk, tk
        from axi.registry import search
        from axi.node import write_package
        from desktop_support import desktop_window
        root = desktop_window(self, tk)
        desk = Desk(root)
        self.addCleanup(desk.worker.shutdown)
        fixture = SPEC.parent
        with patch("axi.ui.filedialog.askopenfilename", side_effect=[
                str(fixture / name) for name in ("cart.json", "cart-expression.json", "cart-validation.json")]), \
                patch("axi.ui.messagebox.askokcancel", return_value=True), \
                patch("axi.ui.simpledialog.askstring", return_value="synthetic test"), \
                patch("axi.ui.messagebox.showinfo") as info:
            desk.buttons["명세 열기"].invoke()
            root.update()
            run = desk.selected()
            desk.buttons["계산식 실행"].invoke()
            self.pump(root, lambda: desk.pending is None)
            self.assertEqual(report(run)["events"][-1]["state"], "COMPLETED")
            desk.buttons["초안 추출"].invoke()
            desk.buttons["경험 관리"].invoke()
            root.update()
            manager = desk.manager
            self.assertTrue(manager.buttons["promote"].instate(["disabled"]))
            for operation, target in [("verify", "validated"), ("promote", "promoted")]:
                manager.buttons[operation].invoke()
                root.update()
                self.assertEqual(manager.item["status"], target)
            with self.assertRaises(ValueError):
                write_package(manager.item["node"], expected_version=9)
            self.assertIn('"costs"', manager.info.get("1.0", "end"))
            manager.buttons["export"].invoke()
            self.assertTrue(Path(info.call_args.args[1]).is_file())
            with patch("axi.ui.messagebox.askyesno", return_value=False):
                manager.buttons["revoke"].invoke()
            self.assertEqual(search("")[0]["status"], "promoted")
            with patch("axi.ui.messagebox.askyesno", return_value=True):
                manager.buttons["revoke"].invoke()
            self.assertEqual(search("")[0]["status"], "revoked")
            self.assertTrue(manager.buttons["export"].instate(["disabled"]))

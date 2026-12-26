import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from axi.storage import control, report, submit

SPEC = Path(__file__).resolve().parents[1] / "fixtures" / "settlement.json"
WORKER = """
from pathlib import Path
import sys, time
from axi.backend import solve_settlement
from axi.storage import execute
def wait(task):
    Path('started').touch()
    until = time.monotonic() + 15
    while not Path('finish').exists():
        if time.monotonic() > until:
            raise TimeoutError()
        time.sleep(.02)
    return solve_settlement(task)
execute(sys.argv[1], wait)
"""


class Controls(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)
        self.run_id = submit(json.loads(SPEC.read_bytes()))
        self.worker = subprocess.Popen([sys.executable, "-I", "-c", WORKER, self.run_id])
        self.addCleanup(self.stop)
        self.await_state(lambda: Path("started").exists())

    def stop(self):
        if self.worker.poll() is None:
            self.worker.kill()
        self.worker.wait(timeout=10)

    def await_state(self, predicate):
        deadline = time.monotonic() + 10
        while not predicate():
            self.assertIsNone(self.worker.poll())
            self.assertLess(time.monotonic(), deadline)
            time.sleep(.04)

    def states(self):
        return [e["state"] for e in report(self.run_id)["events"]]

    def signal(self, action):
        out = subprocess.check_output([sys.executable, "-I", "-m", "axi", "control",
                                       action, self.run_id], timeout=10)
        return json.loads(out)["state"]

    def suspend(self):
        self.assertEqual(self.signal("pause"), "PAUSE_REQUESTED")
        Path("finish").touch()
        self.await_state(lambda: self.states()[-1] == "SUSPENDED")
        self.assertFalse(Path(".axi/objects").exists())

    def test_pause_resume(self):
        self.suspend()
        self.assertEqual(self.signal("resume"), "RUNNING")
        self.assertEqual(self.worker.wait(timeout=10), 0)
        self.assertEqual(self.states()[-3:], ["RUNNING", "EVALUATING", "COMPLETED"])
        with self.assertRaises(ValueError):
            control(self.run_id, "cancel")

    def test_cancel_suspended(self):
        self.suspend()
        self.assertIn(self.signal("cancel"), ("CANCEL_REQUESTED", "CANCELLED"))
        self.assertEqual(self.worker.wait(timeout=10), 0)
        self.assertEqual(self.states()[-1], "CANCELLED")
        self.assertFalse(list(Path(".axi/workspaces").rglob("result.json")))
        self.assertFalse(Path(".axi/objects").exists())

    def test_cancel_during_solve(self):
        control(self.run_id, "cancel")
        Path("finish").touch()
        self.assertEqual(self.worker.wait(timeout=10), 0)
        self.assertEqual(self.states()[-1], "CANCELLED")
        self.assertNotIn("EVALUATING", self.states())

    def test_worker_lost_while_suspended(self):
        self.suspend()
        self.stop()
        self.assertEqual(self.signal("cancel"), "CANCELLED")
        self.assertFalse(Path(".axi/objects").exists())
        with self.assertRaises(ValueError):
            control(self.run_id, "resume")

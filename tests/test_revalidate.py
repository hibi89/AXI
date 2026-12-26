import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.__main__ import automatic, solve
from axi.node import write_package
from axi.registry import change, details, extract, verify
from axi.storage import execute, submit, workspace_authority
from axi.transform import revalidate, review_result

ROOT = Path(__file__).resolve().parents[1] / "fixtures"


def read(name):
    return json.loads((ROOT / (name + ".json")).read_bytes())


NEW = [[{"prices": [2, 3, 4], "discount": 1}, 8],
       [{"prices": [3], "discount": 4}, 0],
       [{"prices": [11, 2], "discount": 0}, 13]]


class Retest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        self.task = read("cart")
        self.original = read("cart-validation")

    def install(self, broken=False):
        plan = read("cart-expression")
        if broken:
            plan["expression"] += " if len(prices)<3 else 0"
        src = submit(self.task)
        execute(src, lambda t: solve(t, supplied=plan))
        node = extract(src)["node"]
        verify(node, 1, self.original)
        change(node, 1, "promote", "test")
        first = submit(self.task)
        automatic(first)
        review_result(first, {"value": 130}, "2099-12-31")
        self.assertEqual(automatic(submit(self.task))["events"][-2]["detail"]["route"], "L0")
        return node

    def test_new_evidence(self):
        node = self.install()
        before = workspace_authority()["authority"]
        for old, extra in ((NEW, NEW), (self.original, self.original), (self.original, NEW[:2]),
                           (self.original, [*NEW[:2], NEW[0]]),
                           (self.original, [*NEW[:2], [self.task["case"], 130]])):
            with self.assertRaises(ValueError):
                revalidate(node, 1, old, extra)
        self.assertEqual(before, workspace_authority()["authority"])
        result = revalidate(node, 1, self.original, NEW)
        self.assertEqual((result["original_passed"], result["passed"]), (4, 3))
        self.assertNotEqual(before, workspace_authority()["authority"])
        self.assertEqual(automatic(submit(self.task))["events"][-2]["detail"]["route"], "L2")
        with self.assertRaises(ValueError):
            revalidate(node, 1, self.original, NEW[::-1])
        self.assertGreater(details(node, 1)["events"][0]["evidence"]["operation_ns"], 0)

    def test_counterexample(self):
        node = self.install(True)
        result = revalidate(node, 1, self.original, NEW)
        self.assertEqual((result["state"], result["original_passed"], result["passed"]),
                         ("quarantined", 4, 2))
        self.assertEqual(result["errors"], [[0, "mismatch"]])
        self.assertEqual(automatic(submit(self.task))["events"][-1]["state"], "HOLD")
        with self.assertRaises(ValueError):
            write_package(node)
        for op in ("promote", "rollback"):
            with self.assertRaises(ValueError):
                change(node, 1, op, "test")

    def test_replacement_must_address_known_failures(self):
        node = self.install(True)
        src = details(node, 1)["version"]["source_run"]
        for version in (2, 3):
            extract(src)
            verify(node, version, self.original)
        change(node, 2, "promote", "test")
        result = revalidate(node, 2, self.original, NEW)
        self.assertEqual(result["state"], "quarantined")
        for v, op in ((1, "rollback"), (3, "promote")):
            with self.assertRaisesRegex(ValueError, "counterexamples"):
                change(node, v, op, "test")
        extract(src)
        with self.assertRaisesRegex(ValueError, "counterexamples"):
            verify(node, 4, self.original)
        with self.assertRaisesRegex(ValueError, "counterexamples"):
            verify(node, 4, self.original + [[NEW[0][0], 0]])
        suite = self.original + NEW[:1]
        self.assertEqual(verify(node, 4, suite)["state"], "quarantined")
        repaired = submit(self.task)
        execute(repaired, lambda t: solve(t, supplied=read("cart-expression")))
        extract(repaired)
        self.assertEqual(verify(node, 5, suite)["state"], "validated")
        change(node, 5, "promote", "corrected")
        from axi.task import digest
        events = automatic(submit(dict(self.task, case=NEW[0][0])))["events"]
        self.assertEqual(events[-2]["detail"]["version"], 5)
        self.assertEqual(events[-1]["detail"]["artifact"], digest({"value": 8}))
        print("AXI_REGRESSION", json.dumps(dict(prior_passed=result["original_passed"],
              fresh_passed=result["passed"], failing=result["errors"], corrected=8,
              recheck_ns=details(node, 2)["events"][0]["evidence"]["operation_ns"])), flush=True)

    def test_archived_node_and_frozen_entry(self):
        from argparse import Namespace
        from axi.arms import authorize
        from axi.node import operate
        from axi.registry import registry, read as version_body
        node = self.install(True)
        with registry() as db:
            frozen = version_body(db, node, 1)
        authorize(frozen)
        exported = Path(write_package(node)["file"])
        revalidate(node, 1, self.original, NEW)
        with self.assertRaises(ValueError):
            authorize(frozen)
        run_id = submit(self.task)
        with self.assertRaises(PermissionError):
            operate(Namespace(file=exported, op="run", run_id=run_id))
        self.assertFalse((Path(".axi/workspaces") / run_id / "out/result.json").exists())

    def test_abort(self):
        node = self.install(True)
        with patch("axi.registry.event", side_effect=RuntimeError("interrupted")):
            with self.assertRaises(RuntimeError):
                revalidate(node, 1, self.original, NEW)
        self.assertEqual(automatic(submit(self.task))["events"][-2]["detail"]["route"], "L0")

    def test_inflight(self):
        from axi.transform import run as original
        node = self.install()
        def retest(*args, **kwargs):
            result = original(*args, **kwargs)
            revalidate(node, 1, self.original, NEW)
            return result
        run = submit(self.task)
        with patch("axi.transform.run", retest):
            final = automatic(run)["events"][-1]
        self.assertEqual((final["state"], final["detail"]["reason"]), ("HOLD", "approval_changed"))
        self.assertFalse((Path(".axi/workspaces") / run / "out/result.json").exists())

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_manager(self):
        from axi.ui import Desk, ExperienceManager, tk
        node = self.install(True)
        window = tk.Tk()
        self.addCleanup(window.destroy)
        desk = Desk(window)
        self.addCleanup(desk.worker.shutdown)
        manager = ExperienceManager(desk)
        Path("new.json").write_text(json.dumps(NEW), encoding="utf8")
        with patch("axi.ui.filedialog.askopenfilename",
                   side_effect=[str(ROOT / "cart-validation.json"), "new.json"]), \
                patch("axi.ui.messagebox.askyesno", return_value=True):
            manager.buttons["revalidate"].invoke()
        self.assertEqual(details(node, 1)["version"]["status"], "quarantined")
        self.assertTrue(manager.buttons["revalidate"].instate(["disabled"]))

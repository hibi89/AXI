import json
from axi.transform import revalidate
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi.__main__ import automatic, solve
from axi.expression import Program
from axi.registry import extract, verify, change, search
from axi.storage import execute, submit, workspace_authority
from axi.task import digest
from axi.transform import counterexample, repair

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = json.loads((ROOT / "docs/repair/v1/examples.json").read_bytes())


class RepairWorkspace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)

    def quarantine(self, case):
        task = json.loads((ROOT / "fixtures/cart.json").read_bytes())
        task["objective"] = task["requirements"][0]["text"] = "Synthetic " + case["id"]
        task["case"] = case["source"]
        source = submit(task)
        execute(source, lambda t: solve(t, supplied={"expression":case["broken"]}))
        node = extract(source)["node"]
        verify(node, 1, case["original"])
        change(node, 1, "promote", "baseline")
        inputs, value = case["counter"]
        run = submit(dict(task, case=inputs))
        automatic(run)
        expected = {"value":value}
        preview = counterexample(run, expected)
        counterexample(run, expected, approve=preview["evidence"])
        self.task, self.node = task, node
        self.args = node, 1, case["original"], [(run, expected)]


class Synthesis(RepairWorkspace):
    def compare(self, case):
        self.quarantine(case)
        before = workspace_authority()
        with patch("axi.__main__.Ollama", side_effect=AssertionError("no model")):
            proposal = repair(*self.args)
        self.assertEqual(proposal["status"], "PROPOSED", proposal)
        self.assertEqual(proposal["eligible"], 1)
        self.assertEqual(workspace_authority(), before)
        with self.assertRaises(ValueError):
            repair(*self.args, approve="0"*64)
        draft = repair(*self.args, approve=proposal["evidence"])
        self.assertEqual(draft["status"], "DRAFT")
        self.assertEqual(search(self.node)[-1]["status"], "draft")
        with self.assertRaises(ValueError):
            repair(*self.args, approve=proposal["evidence"])
        with self.assertRaises(ValueError):
            change(self.node, 2, "promote", "premature")
        base = case["original"] + [case["counter"]]
        with self.assertRaises(ValueError):
            verify(self.node, 2, base)
        with self.assertRaises(ValueError):
            verify(self.node, 2, base[1:]+case["fresh"])
        verified = verify(self.node, 2, base+case["fresh"])
        self.assertEqual(verified["state"], "validated")
        change(self.node, 2, "promote", "synthetic")
        old_count = new_count = calls = 0
        for inputs, target in case["unseen"]:
            old_count += Program(case["broken"]).run(inputs) == target
            events = automatic(submit(dict(self.task, case=inputs)))["events"]
            self.assertEqual(events[-1]["state"], "COMPLETED")
            new_count += events[-1]["detail"]["artifact"] == digest({"value":target})
            calls += events[-2]["detail"]["model_calls"]
        print("REPAIR_PROBE", json.dumps(dict(problem=case["id"], candidates=len(proposal["candidates"]),
              eligible=proposal["eligible"], ns=proposal["search_ns"], baseline=old_count,
              corrected=new_count, n=len(case["unseen"]), calls=calls)), flush=True)
        self.assertEqual(new_count, 3)
        self.assertEqual(calls, 0)

    def test_conditional(self):
        self.compare(EXAMPLES[0])

    def test_arithmetic(self):
        self.compare(EXAMPLES[1])

    def test_ambiguous(self):
        self.quarantine(dict(EXAMPLES[1], broken="amount + credit if credit else amount - credit"))
        result = repair(*self.args)
        self.assertEqual(result["reason"], "ambiguous", result)
        self.assertGreater(result["eligible"], 1)
        self.assertEqual(len(search(self.node)), 1)

    def test_no_fit(self):
        self.quarantine(dict(EXAMPLES[1], broken="amount"))
        self.assertEqual(repair(*self.args)["reason"], "no_fit")
        self.assertEqual(repair(self.node, 1, [], [])["status"], "HOLD")

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_repair_ui(self):
        from axi.ui import Desk, ExperienceManager, tk
        from desktop_support import desktop_window
        self.quarantine(EXAMPLES[1])
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        run, expected = self.args[3][0]
        desk.refresh(run)
        manager = ExperienceManager(desk)
        Path("original.json").write_text(json.dumps(self.args[2]), encoding="utf8")
        Path("expected.json").write_text(json.dumps(expected), encoding="utf8")
        with patch("axi.ui.filedialog.askopenfilename", side_effect=["original.json", "expected.json"]*2), \
                patch("axi.ui.messagebox.askyesno", side_effect=[False, True]):
            manager.buttons["repair"].invoke()
            self.assertEqual(len(search(self.node)), 1)
            manager.buttons["repair"].invoke()
        self.assertEqual(search(self.node)[-1]["status"], "draft")


STRESS = json.loads((ROOT / "docs/repair/v2/examples.json").read_bytes())


class RepairLimits(RepairWorkspace):
    def exercise(self, case):
        self.quarantine(case)
        before = workspace_authority()
        proposal = repair(*self.args)
        self.assertEqual(before, workspace_authority())
        stats = dict(problem=case["id"], candidates=len(proposal["candidates"]),
                     eligible=proposal["eligible"], ns=proposal["search_ns"],
                     status=proposal["status"], calls=proposal["model_calls"])
        if case["id"] == "limit_36":
            self.assertEqual((proposal["status"], proposal["reason"]), ("HOLD", "limit"))
            self.assertEqual((stats["candidates"], stats["eligible"]), (32, 1))
            self.assertEqual(repair(*self.args, approve="0"*64)["status"], "HOLD")
            self.assertEqual(before, workspace_authority())
            self.assertEqual(len(search(self.node)), 1)
            return stats
        self.assertEqual(proposal["status"], "PROPOSED", proposal)
        if case["id"] == "limit_32":
            self.assertEqual(stats["candidates"], 32)
        draft = repair(*self.args, approve=proposal["evidence"])
        self.assertEqual(draft["version"], 2)
        checked = verify(self.node, 2, case["original"] + [case["counter"]] + case["fresh"])
        stats.update(validation=checked["state"], passed=checked["passed"], n=checked["n"])
        if case["id"] == "two_faults":
            self.assertEqual((checked["state"], checked["passed"]), ("quarantined", 6))
            with self.assertRaises(ValueError):
                change(self.node, 2, "promote", "partial")
            self.assertEqual(automatic(submit(dict(self.task, case=case["unseen"][0][0])))["events"][-1]["state"], "HOLD")
            return stats
        self.assertEqual(checked["state"], "validated")
        change(self.node, 2, "promote", "synthetic")
        old = new = lost = 0
        for inputs, target in case["unseen"]:
            baseline = digest(Program(case["broken"]).run(inputs)) == digest(target)
            events = automatic(submit(dict(self.task, case=inputs)))["events"]
            self.assertEqual(events[-1]["state"], "COMPLETED")
            correct = events[-1]["detail"]["artifact"] == digest({"value":target})
            old += baseline
            new += correct
            lost += baseline and not correct
            stats["calls"] += events[-2]["detail"]["model_calls"]
        stats.update(baseline=old, corrected=new, total=len(case["unseen"]), lost=lost)
        return stats


def make_probe(case):
    def test(self):
        stats = self.exercise(case)
        print("REPAIR_LIMIT", json.dumps(stats), flush=True)
        self.assertEqual(stats["calls"], 0)
        if "total" in stats:
            self.assertEqual((stats["corrected"], stats["lost"]), (stats["total"], 0))
    return test


for index, example in enumerate(STRESS):
    setattr(RepairLimits, f"test_{index:02}_{example['id']}", make_probe(example))


class BranchTrial(RepairWorkspace):
    def compare_branches(self, sound):
        from axi.backend40 import score
        case = dict(STRESS[-1])
        if sound:
            case["broken"] = "amount + credit if amount >= 0 else -abs(amount) - credit"
        self.quarantine(case)
        proposal = repair(*self.args)
        self.assertEqual(proposal["status"], "PROPOSED", proposal)
        repair(*self.args, approve=proposal["evidence"])
        positive = case["original"] + [case["counter"]] + EXAMPLES[1]["fresh"]
        program = Program(proposal["expression"])
        passed, errors = score(program, positive)
        self.assertEqual((passed, errors), (7, []))
        negative_errors = len(score(program, case["unseen"])[1])
        self.assertEqual(negative_errors, 0 if sound else 2)
        before = workspace_authority()
        with self.assertRaisesRegex(ValueError, "untested conditional arms: 1/2"):
            verify(self.node, 2, positive)
        from axi.transform import CoverageHold
        with self.assertRaises(CoverageHold) as held:
            verify(self.node, 2, positive)
        self.assertEqual((held.exception.missing, held.exception.total), (1, 2))
        self.assertEqual(before, workspace_authority())
        self.assertEqual(search(self.node)[-1]["status"], "draft")
        with self.assertRaises(ValueError):
            change(self.node, 2, "promote", "uncovered")
        result = verify(self.node, 2, positive + [case["fresh"][-1]])
        self.assertEqual(result["state"], "validated" if sound else "quarantined")
        self.assertEqual((result["covered_arms"], result["conditional_arms"]), (2, 2))
        if sound:
            change(self.node, 2, "promote", "covered")
        print("BRANCH_TRIAL", json.dumps(dict(sound=sound, exact=passed, negative_errors=negative_errors,
              held=True, added=result["n"]-passed, state=result["state"])), flush=True)

    def test_partial(self):
        self.compare_branches(False)

    def test_sound(self):
        self.compare_branches(True)

    def test_nested(self):
        from axi.transform import _RepairCheck
        program = _RepairCheck("(a if b else 0) if c else 0")
        for b, c, expected in [(0, 0, 3), (1, 1, 1), (0, 1, 0)]:
            program.run(dict(a=5, b=b, c=c))
            self.assertEqual(len(program.pending), expected)


CHAIN = json.loads((ROOT / "docs/repair/v4/examples.json").read_bytes())


class ConsecutiveRepair(RepairWorkspace):
    def prepare(self):
        task = json.loads((ROOT / "fixtures/cart.json").read_bytes())
        task["objective"] = task["requirements"][0]["text"] = CHAIN["id"]
        task["case"] = CHAIN["source"]
        self.source = submit(task)
        execute(self.source, lambda t: solve(t, supplied={"expression": CHAIN["broken"]}))
        node = extract(self.source)["node"]
        verify(node, 1, CHAIN["original"])
        change(node, 1, "promote", "synthetic")
        self.assertEqual(revalidate(node, 1, CHAIN["original"], CHAIN["refresh"])["state"], "promoted")
        self.task, self.node = task, node

    def test_consecutive(self):
        self.prepare()
        suite = CHAIN["original"]
        node = self.node
        plans = [CHAIN["broken"]]
        probes = []
        calls = 0
        for version, phase in enumerate(("first", "second"), 1):
            failed, fresh = CHAIN[phase], CHAIN[phase+"Fresh"]
            if version == 2:
                with self.assertRaises(ValueError):
                    revalidate(node, version, suite, CHAIN["refresh"])
            outcome = revalidate(node, version, suite, failed)
            self.assertEqual((outcome["state"], outcome["passed"]), ("quarantined", 1))
            args = (node, version, suite)
            before = workspace_authority()
            for invalid in (None, failed[::-1], failed[:-1], CHAIN["refresh"],
                            failed[:-1]+[[failed[-1][0], 999]]):
                held = repair(*args, failed_checks=invalid)
                reason = "failed_checks_required" if invalid is None else "failed_checks_mismatch"
                self.assertEqual(held, dict(status="HOLD", reason=reason))
            proposal = repair(*args, failed_checks=failed)
            self.assertEqual(proposal["status"], "PROPOSED", proposal)
            self.assertEqual(workspace_authority(), before)
            plans.append(proposal["expression"])
            calls += proposal["model_calls"]
            probes.append(dict(n=proposal["total"], candidates=len(proposal["candidates"]),
                               eligible=proposal["eligible"], ns=proposal["search_ns"]))
            stale = repair(*args, failed_checks=failed[::-1], approve=proposal["evidence"])
            self.assertEqual(stale, dict(status="HOLD", reason="failed_checks_mismatch"))
            self.assertEqual(workspace_authority(), before)
            saved = repair(*args, failed_checks=failed, approve=proposal["evidence"])
            self.assertEqual(saved["version"], version+1)
            draft = (node, version+1)
            with self.assertRaises(ValueError):
                verify(*draft, suite + failed[:-1] + fresh)
            with self.assertRaises(ValueError):
                verify(*draft, suite + failed + CHAIN["refresh"])
            if version == 2:
                with self.assertRaises(ValueError):
                    verify(*draft, suite[1:] + failed + fresh)
            suite = suite + failed + fresh
            self.assertEqual(verify(*draft, suite)["state"], "validated")
            change(*draft, "promote", "checked")
        rows = []
        for inputs, target in CHAIN["unseen"]:
            row = [digest(Program(p).run(inputs)) == digest(target) for p in plans[:2]]
            events = automatic(submit(dict(self.task, case=inputs)))["events"]
            self.assertEqual(events[-1]["state"], "COMPLETED")
            calls += events[-2]["detail"]["model_calls"]
            rows.append(row + [events[-1]["detail"]["artifact"] == digest({"value":target})])
        lost = sum(a and not b for row in rows for a,b in zip(row, row[1:]))
        totals = list(map(sum, zip(*rows)))
        print("CHAIN_TRIAL", json.dumps(dict(rows=rows, totals=totals, lost=lost, calls=calls,
              probes=probes, final_checks=len(suite))), flush=True)
        self.assertEqual((totals, lost, calls), ([2, 4, 6], 0, 0))

    @unittest.skipUnless(os.name == "nt" or os.environ.get("DISPLAY"), "requires desktop")
    def test_failed_suite_ui(self):
        from axi.ui import Desk, ExperienceManager, tk
        from desktop_support import desktop_window
        self.prepare()
        revalidate(self.node, 1, CHAIN["original"], CHAIN["first"])
        desk = Desk(desktop_window(self, tk))
        self.addCleanup(desk.worker.shutdown)
        desk.refresh(self.source)
        manager = ExperienceManager(desk)
        for key in ("original", "first"):
            Path(key).write_text(json.dumps(CHAIN[key]), encoding="utf8")
        with patch("axi.ui.filedialog.askopenfilename", side_effect=["original", "first"]), \
                patch("axi.ui.messagebox.askyesno", return_value=True):
            manager.buttons["repair"].invoke()
        self.assertEqual(search(self.node)[-1]["status"], "draft")

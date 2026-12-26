"""Learn a bounded cart rule from examples, never from the validation fixture."""
from contextlib import chdir
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from axi import registry, storage, transform
from axi.__main__ import automatic


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = [[dict(prices=[50,90], discount=10),130],
            [dict(prices=[3,7], discount=14),0],
            [dict(prices=[8,11,1], discount=4),16]]


class Induction(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(chdir(tmp.name))
        self.task = json.loads((ROOT/"fixtures/cart.json").read_bytes())
        self.probes = json.loads((ROOT/"fixtures/cart-validation.json").read_bytes())
        self.enterContext(patch("axi.model.Ollama.generate", side_effect=AssertionError("generation")))

    def test_holds(self):
        for rows, reason in ((EXAMPLES[:2], "example_count"),
                             (EXAMPLES + EXAMPLES[:1], "duplicate_example"),
                             (EXAMPLES + [[dict(prices=[True], discount=2), 0]], "outside_example_scope"),
                             (EXAMPLES + [[dict(prices=[1], discount=0), 11]], "no_matching_rule"),
                             ([EXAMPLES[0], [dict(prices=[3,7], discount=3),7],
                               [dict(prices=[4], discount=1),3]], "ambiguous_rule")):
            out = transform.induce(self.task, rows)
            self.assertEqual((out["status"], out["reason"]), ("HOLD", reason))
        self.assertFalse(Path(".axi").exists())

    def test_independent_checks(self):
        proposed = transform.induce(self.task, EXAMPLES)
        self.assertEqual(proposed["status"], "PROPOSED")
        self.assertEqual(proposed["plan"]["expression"], "max(0,sum(prices)-discount)")
        other = deepcopy(self.task)
        other["environment_fingerprint"] = "another"
        self.assertEqual(transform.induce(other, EXAMPLES, proposed["evidence"])["reason"], "proposal_changed")
        self.assertFalse(Path(".axi").exists())
        draft = transform.induce(self.task, EXAMPLES, proposed["evidence"])
        node = draft["node"]
        self.assertEqual(draft["status"], "DRAFT")
        with self.assertRaises(ValueError):
            registry.change(node, 1, "promote", "early")
        with self.assertRaisesRegex(ValueError, "training input"):
            registry.verify(node, 1, self.probes+EXAMPLES[1:2])
        self.assertEqual(registry.verify(node, 1, self.probes)["state"], "validated")
        registry.change(node, 1, "promote", "synthetic")
        for prices in ([True], [-1], [[1]], ["9"]):
            other = deepcopy(self.task)
            other["case"]["prices"] = prices
            last = automatic(storage.submit(other))["events"][-1]
            self.assertEqual((last["state"], last["detail"]["reason"]), ("HOLD","outside_example_scope"))
            self.assertNotIn("artifact", last["detail"])
        with self.assertRaises(ValueError):
            transform.revalidate(node, 1, self.probes, EXAMPLES)

    def test_another_rule(self):
        t = deepcopy(self.task)
        t["case"] = dict(boxes=[4,3], units=2)
        t["objective"] = t["requirements"][0]["text"] = "Multiply the sum by units."
        pairs = [[t["case"],14], [dict(boxes=[2],units=5),10], [dict(boxes=[],units=3),0]]
        self.assertEqual(transform.induce(t,pairs)["plan"]["expression"], "sum(boxes)*units")

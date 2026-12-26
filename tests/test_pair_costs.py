import unittest

from axi.backend40 import paired_costs


def row(arm, rep, state, duration, *counts):
    return dict(arm=arm, rep=rep, split="test", id="same", status=state, wall_ns=duration,
                usage=[dict(prompt_tokens=n, eval_tokens=0) for n in counts]
                if state != "NOT_RUN" else None)


class Pairs(unittest.TestCase):
    def test_failures_and_costs(self):
        rows = [row("B0", 0, "PASS", 10, 4), row("B5", 1, "PASS", 20, 3),
                row("B0", 1, "FAILED", 30, 8), row("B5", 0, "FAILED", 15)]
        data = paired_costs(rows, "B5")
        self.assertEqual((data["gained"], data["lost"], data["fewer_calls_slower"]), (1, 1, 1))
        self.assertEqual(data["median_delta_ns"], -2.5)
        self.assertEqual(data["savings"], dict(calls=0.5, prompt_tokens=0.75,
                                               eval_tokens=None, wall_ns=0.125))
        rows[1]["usage"][0]["prompt_tokens"] = None
        self.assertIsNone(paired_costs(rows, "B5")["savings"]["prompt_tokens"])

    def test_missing_and_ambiguous(self):
        rows = [row("B0", 0, "PASS", 10, 4), row("B5", 0, "NOT_RUN", None)]
        data = paired_costs(rows, "B5")
        self.assertEqual(data["missing"], 1)
        self.assertIsNone(data["median_delta_ns"])
        self.assertIsNone(data["savings"])
        with self.assertRaisesRegex(ValueError, "duplicate pair"):
            paired_costs(rows + rows, "B5")
        rows[1]["split"] = "other"
        with self.assertRaisesRegex(ValueError, "unmatched pair"):
            paired_costs(rows, "B5")

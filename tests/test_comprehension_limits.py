import unittest
from axi.expression import Program, check


class ComprehensionLimits(unittest.TestCase):
    def test_boundaries(self):
        seq = Program("[x for x in items]")
        for size in (0, 1, 255, 512):
            items = list(range(size))
            self.assertEqual(seq.run({"items":items}), items)
        for length in (256, 257):
            expr = Program("{key:x for x in range(8)}")
            if length == 256:
                self.assertEqual(expr.run({"key":"k"*length}), {"k"*length:7})
            else:
                with self.assertRaises(ValueError):
                    expr.run({"key":"k"*length})
        with self.assertRaisesRegex(ValueError, "collection limit"):
            Program("[x for x in range(257) for y in range(2)]").run({})

    def test_replacement_and_budget(self):
        seq = Program("[text for i in range(9)]")
        for length in (454, 455):
            text = "v"*length
            if length == 454:
                self.assertEqual(seq.run({"text":text}), check([text]*9))
            else:
                with self.assertRaises(ValueError):
                    seq.run({"text":text})
        replace = Program("{'x': text if i%2 else 'a' for i in range(500)}")
        self.assertEqual(replace.run({"text":"z"*800}), {"x":"z"*800})
        # A temporary excess must fail even when the final value would fit.
        with self.assertRaises(ValueError):
            Program("{k:text if i==0 else '' for i in range(2) for k in keys}").run(
                {"text":"a"*2100, "keys":["a","b"]})

    def test_depth(self):
        deep = "0"
        for _ in range(12):
            deep = "[" + deep + "]"
        with self.assertRaisesRegex(ValueError, "value limits"):
            Program("[" + deep + " for i in range(1)]").run({})

    def test_linear_validation(self):
        from unittest.mock import patch
        calls = 0

        def counted(*args, **kwargs):
            nonlocal calls
            calls += 1
            return check(*args, **kwargs)

        with patch("axi.expression.check", counted):
            result = Program("[i for i in range(500)]").run({})
        self.assertEqual(result, list(range(500)))
        self.assertLess(calls, 500 * 12)

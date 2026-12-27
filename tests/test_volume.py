"""Protect the per-side count and alternating order used in the volume run."""

import unittest

from examples.volume import collect


class VolumeTests(unittest.TestCase):
    def test_block_totals_exclude_warmup(self):
        calls = {"a": 0, "b": 0}

        def observe(side):
            calls[side] += 1
            return 50 if calls[side] <= 10 else {"a": 1, "b": 2}[side]

        result = collect(observe)
        self.assertEqual(calls, {"a": 10010, "b": 10010})
        self.assertEqual([p["order"] for p in result], ["AB", "BA"] * 50)
        self.assertTrue(all(p["a"] == 100 and p["b"] == 200 for p in result))

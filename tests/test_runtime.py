"""Exercise the portable scripts without installed packages."""

import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "flamegraph-benchmark" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from paired import compare
from workload import indexed, scan


def fixture(n=10):
    context = {
        "scenario": "lookup",
        "platform": "lab",
        "mode": "warm",
        "metric": "latency",
        "unit": "ms",
        "better": "lower",
    }
    return {
        "before": dict(revision="A", **context),
        "after": dict(revision="B", **context),
        "pairs": [
            {
                "id": str(i),
                "order": "AB" if i % 2 == 0 else "BA",
                "a": [10] * 10,
                "b": [8] * 10,
            }
            for i in range(n)
        ],
    }


class Comparison(unittest.TestCase):
    def test_constant_speedup(self):
        out = compare(fixture())
        self.assertEqual(out["p50"]["improvement_pct"], 20)
        self.assertEqual(out["p95"]["delta_ci95"], [-2, -2])
        self.assertEqual(out["pairs"], 10)
        self.assertEqual(out["samples_per_side"], 100)
        self.assertNotIn("approved", out)

    def test_tail_regression_survives_median_win(self):
        d = fixture()
        for p in d["pairs"]:
            p["b"][-1] = 15
        out = compare(d)
        self.assertGreater(out["p50"]["improvement_pct"], 0)
        self.assertEqual(out["p95"]["improvement_pct"], -50)

    def test_uneven_blocks_preserve_pairing_and_zeros_in_deltas(self):
        d = fixture()
        for i, p in enumerate(d["pairs"]):
            p["a"] = [i + 1] * (10 + i)
            p["b"] = p["a"][:]
        out = compare(d)
        self.assertEqual(out["p50"]["delta_ci95"], [0, 0])
        self.assertEqual(out["p95"]["delta_ci95"], [0, 0])

    def test_higher_and_low_sample(self):
        d = fixture(2)
        for key in ("before", "after"):
            d[key].update(metric="throughput", unit="items/s", better="higher")
        out = compare(d)
        self.assertEqual(out["p50"]["improvement_pct"], -20)
        self.assertIsNone(out["p50"]["delta_ci95"])
        self.assertIsNone(out["p95"])
        self.assertTrue(out["warnings"])

    def test_noise(self):
        d = fixture()
        for p in d["pairs"][::2]:
            p["b"] = [12] * 10
        lo, hi = compare(d)["p50"]["delta_ci95"]
        self.assertLessEqual(lo, 0)
        self.assertGreaterEqual(hi, 0)

    def test_reject_context_changes(self):
        for field in ("platform", "mode", "scenario", "unit", "better", "metric"):
            d = fixture()
            d["after"][field] = "changed"
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare(d)

    def test_reject_corrupt_pairs(self):
        for key, value in (
            ("id", "1"),
            ("order", "AA"),
            ("a", []),
            ("b", [1]),
            ("b", [math.nan] * 10),
            ("a", [True] * 10),
            ("a", [0] * 10),
            ("b", [-2] * 10),
            ("a", [math.inf] * 10),
        ):
            d = fixture()
            d["pairs"][0][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                compare(d)

    def test_order_bias(self):
        d = fixture()
        for p in d["pairs"]:
            p["order"] = "AB"
        self.assertTrue(compare(d)["warnings"])

    def test_cli_rejects_incomplete_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad data.json"
            p.write_text('{"pairs":[]}', encoding="utf-8")
            run = subprocess.run(
                [sys.executable, "-B", SCRIPTS / "paired.py", p],
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(run.returncode, 2)
        self.assertFalse(run.stdout)
        self.assertNotIn("Traceback", run.stderr)


class Workload(unittest.TestCase):
    def test_values_and_order(self):
        for keys, queries, expected in [
            ([], [1], []),
            ([1], [], []),
            ([3, 2, 3], [2, 3, 5, 2], [2, 3, 2]),
        ]:
            for method in (scan, indexed):
                self.assertEqual(method(keys, queries), expected)

    def test_portable_smoke(self):
        run = subprocess.run(
            [sys.executable, "-B", SCRIPTS / "workload.py", "tiny"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(run.stdout)
        self.assertEqual(data["before"]["mode"], "warm")
        self.assertGreater(data["peak_bytes"]["B"], 0)
        self.assertIsNotNone(compare(data)["p95"])


if __name__ == "__main__":
    unittest.main()

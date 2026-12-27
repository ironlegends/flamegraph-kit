"""Decision contracts are separate from statistical estimates."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for folder in (
    "flamegraph-prioritize",
    "flamegraph-regression",
    "flamegraph-benchmark",
):
    sys.path.insert(0, str(ROOT / "skills" / folder / "scripts"))
from gate import evaluate
from paired import compare
from rank import rank


class Decisions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads((ROOT / "examples/batch.json").read_text())
        cls.summary = compare(cls.raw)

    def verdict(self, **kw):
        conf = {"minimum": 1000, "tail": 0, "correct": "yes", "peak": None}
        conf.update(kw)
        return evaluate(self.summary, **conf)["verdict"]

    def test_win_subject_to_budget(self):
        self.assertEqual(self.verdict(), "PASS")
        self.assertEqual(self.verdict(peak=131072), "REJECT")
        self.assertEqual(self.verdict(minimum=4000000), "HOLD")

    def test_parity_required(self):
        self.assertEqual(self.verdict(correct="unknown"), "HOLD")
        self.assertEqual(self.verdict(correct="no"), "REJECT")

    def test_p95_uncertain_and_breach(self):
        for ci, expected in [([-5, 10], "HOLD"), ([1, 9], "REJECT"), (None, "HOLD")]:
            with self.subTest(ci=ci):
                data = {
                    **self.summary,
                    "p95": {**self.summary["p95"], "delta_ci95": ci},
                }
                self.assertEqual(evaluate(data, 0, 0, "yes", None)["verdict"], expected)

    def test_missing_or_unbalanced_measurements(self):
        for field, value in [("p95", None), ("peak_bytes", None), ("order_AB", 0)]:
            d = {**self.summary, field: value}
            self.assertEqual(evaluate(d, 100, 10, "yes", 200000)["verdict"], "HOLD")

    def test_zero_boundary_not_a_gain(self):
        d = {**self.summary, "p50": {**self.summary["p50"], "delta_ci95": [-5, 0]}}
        self.assertEqual(evaluate(d, 0, 0, "yes", None)["verdict"], "HOLD")

    def test_intervals_cannot_replace_measurements(self):
        d = {**self.summary, "p50": {"delta_ci95": [-20, -10]}}
        self.assertEqual(evaluate(d, 0, 0, "yes", None)["verdict"], "HOLD")
        d["p50"] = {**self.summary["p50"], "delta": 0}
        with self.assertRaises(ValueError):
            evaluate(d, 0, 0, "yes", None)

    def test_higher_is_better(self):
        d = {
            **self.summary,
            "before": {**self.summary["before"], "better": "higher"},
            "after": {**self.summary["after"], "better": "higher"},
        }
        for key in ("p50", "p95"):
            d[key] = {**d[key], "improvement_pct": -d[key]["improvement_pct"]}
        self.assertEqual(evaluate(d, 0, 0, "yes", None)["verdict"], "REJECT")

    def test_rank_by_absolute_eligible_cost(self):
        data = [
            {"name": "sort", "critical_ms": 4, "calls": 12000, "speedup": 10},
            {"name": "fetch", "critical_ms": 24, "calls": 10000, "speedup": 2},
        ]
        out = rank(data)
        self.assertEqual([p["name"] for p in out], ["fetch", "sort"])
        self.assertAlmostEqual(out[0]["seconds"], 120)
        self.assertAlmostEqual(out[1]["seconds"], 43.2)

    def test_invalid_statistics(self):
        for bad in [-2, 0, 1, False, float("inf")]:
            with self.assertRaises(ValueError):
                rank([{"name": "a", "calls": 10, "critical_ms": 1, "speedup": bad}])

    def test_dispatch_and_failure_status(self):
        cmd = [sys.executable, "-I", "-B", ROOT / "kit.py", "check", "--help"]
        r = subprocess.run(cmd, capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode, 0)
        self.assertIn("--max-tail", r.stdout)

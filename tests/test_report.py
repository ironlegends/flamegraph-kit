"""Exercise the standalone report CLI using hand-checked comparator summaries."""

import io
import json
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

REPORT = (
    Path(__file__).resolve().parents[1] / "skills/flamegraph-report/scripts/report.py"
)


def summary():
    context = {
        "scenario": "lookup",
        "platform": "lab",
        "mode": "warm",
        "metric": "latency",
        "unit": "ms",
        "better": "lower",
    }
    return {
        "before": dict(context, revision="scan"),
        "after": dict(context, revision="index"),
        "pairs": 10,
        "order_AB": 5,
        "samples_per_side": 100,
        "warnings": [],
        "p50": {
            "before": 10,
            "after": 8,
            "delta": -2,
            "improvement_pct": 20,
            "delta_ci95": [-3, -1],
        },
        "p95": {
            "before": 20,
            "after": 30,
            "delta": 10,
            "improvement_pct": -50,
            "delta_ci95": [7, 12],
        },
    }


class ReportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "report.html"

    def generate(self, *scenarios):
        paths = []
        for i, data in enumerate(scenarios):
            path = self.out.with_name(f"{i}.json")
            path.write_text(json.dumps(data), encoding="utf-8")
            paths.append(str(path))
        with patch.object(sys, "argv", [str(REPORT), *paths, "--out", str(self.out)]):
            runpy.run_path(str(REPORT), run_name="__main__")
        return self.out.read_text(encoding="utf-8")

    def test_offline_report_preserves_both_directions_and_intervals(self):
        other = summary()
        for side in ("before", "after"):
            other[side].update(
                scenario="push", better="higher", unit="ops/s", metric="throughput"
            )
        other["p50"]["improvement_pct"] = -20
        other["p95"]["improvement_pct"] = 50
        page = self.generate(summary(), other)
        for expected in (
            "lookup",
            "push",
            "ops/s",
            "+20%",
            "-50%",
            "-20%",
            "+50%",
            "-3 to -1",
            "7 to 12",
            "scan",
            "index",
        ):
            self.assertIn(expected, page)
        self.assertEqual(page.count('type="radio"'), 2)
        self.assertIn("default-src 'none'", page)
        for external in ("http:", "https:", "@import", "<script", "url("):
            self.assertNotIn(external, page)

    def test_peak_bytes_and_fresh_destinations(self):
        data = dict(summary(), peak_bytes={"A": 1276, "B": 164136})
        self.assertIn("164,136", self.generate(data))
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.generate(summary())
        self.assertIn("164,136", self.out.read_text(encoding="utf-8"))

    def test_missing_tail_is_distinct_from_zero_and_text_stays_inert(self):
        data = summary()
        data.update(
            pairs=2,
            order_AB=1,
            samples_per_side=4,
            p95=None,
            warnings=["Slow <img> & noisy"],
        )
        data["p50"]["delta_ci95"] = None
        data["before"]["revision"] = "</style><script>alert(1)</script>"
        page = self.generate(data)
        self.assertIn("Withheld", page)
        self.assertIn("Descriptive only", page)
        self.assertIn("Slow &lt;img&gt; &amp; noisy", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<script>", page)

    def test_invalid_second_input_does_not_replace_existing_report(self):
        self.out.write_text("previous", encoding="utf-8")
        for changes in (
            {"pairs": True},
            {"order_AB": 11},
            {"p95": None},
            {"before": []},
            {"warnings": "oops"},
            {"p50": []},
            *(
                {"p50": dict(summary()["p50"], **change)}
                for change in (
                    {"delta_ci95": [0, -1]},
                    {"delta_ci95": [0, float("inf")]},
                    {"after": float("nan")},
                    {"before": 0},
                    {"delta": 2},
                    {"improvement_pct": -20},
                )
            ),
        ):
            with self.subTest(changes=changes), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    self.generate(summary(), dict(summary(), **changes))
                self.assertEqual(error.exception.code, 2)
                self.assertEqual(self.out.read_text(encoding="utf-8"), "previous")

    def test_overview_flags_losses_and_uncertain_estimates(self):
        data = summary()
        data["p50"]["delta_ci95"] = [-3, 0]
        page = self.generate(data)
        overview = page.split("<tbody>")[1].split("</tbody>")[0]
        self.assertIn("Uncertain", overview)
        self.assertIn("Loss", overview)
        self.assertNotIn("Gain", overview)

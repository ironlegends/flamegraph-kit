"""Screen paired.py output against explicit thresholds in the original units."""

import argparse
import json
import math
from pathlib import Path


def number(x):
    return type(x) in (float, int) and math.isfinite(x)


def evaluate(summary, minimum, tail, correct, peak):
    if not isinstance(summary, dict) or not all(
        number(x) and x >= 0 for x in (minimum, tail)
    ):
        raise ValueError("Provide a summary and nonnegative finite budgets")
    if peak is not None and (type(peak) is not int or peak < 0):
        raise ValueError("Peak budget must be a nonnegative integer")
    if correct not in ("yes", "no", "unknown"):
        raise ValueError("Expected yes, no or unknown")
    a, b = summary.get("before"), summary.get("after")
    if not all(
        isinstance(t, dict)
        and all(
            isinstance(t.get(k), str) and t[k].strip()
            for k in (
                "revision",
                "metric",
                "scenario",
                "unit",
                "platform",
                "mode",
                "better",
            )
        )
        for t in (a, b)
    ):
        raise ValueError("Missing experiment labels")
    if {**a, "revision": None} != {**b, "revision": None} or a["better"] not in (
        "higher",
        "lower",
    ):
        raise ValueError("Inconsistent comparison")
    reject = []
    hold = []
    if correct == "no":
        reject.append("Behavior changed")
    elif correct == "unknown":
        hold.append("Equivalence unverified")
    n, ab, count = (summary.get(k) for k in ("pairs", "order_AB", "samples_per_side"))
    if (
        not all(type(x) is int for x in (n, ab, count))
        or n < 8
        or count < max(n, 100)
        or ab * 2 != n
    ):
        hold.append("Insufficient or unbalanced observations")
    for key in ("p50", "p95"):
        row = summary.get(key)
        ci = row.get("delta_ci95") if isinstance(row, dict) else None
        if ci is None:
            hold.append(f"{key} interval unavailable")
            continue
        if (
            not isinstance(ci, list)
            or len(ci) != 2
            or not all(number(x) for x in ci)
            or ci[0] > ci[1]
        ):
            raise ValueError(f"Invalid {key} interval")
        # Normalize so a positive difference always means a gain.
        low, high = ci if a["better"] == "higher" else (-ci[1], -ci[0])
        if not all(k in row for k in ("before", "after", "delta", "improvement_pct")):
            hold.append(f"{key} point estimate unavailable")
            continue
        start, end, delta, pct = (
            row[k] for k in ("before", "after", "delta", "improvement_pct")
        )
        if not all(number(x) for x in (start, end, delta, pct)) or min(start, end) <= 0:
            raise ValueError(f"Invalid {key} estimate")
        gain = delta if a["better"] == "higher" else -delta
        if delta != end - start or not math.isclose(pct, gain / start * 100):
            raise ValueError(f"Inconsistent {key} estimate")
        if key == "p50" and (low <= 0 or low < minimum):
            if high <= 0:
                reject.append("No median gain")
            else:
                hold.append("Useful median gain unproven")
        elif key == "p50" and (gain <= 0 or gain < minimum):
            hold.append("Observed median misses target")
        if key == "p95":
            if high < -tail:
                reject.append("Tail budget breached")
            elif low < -tail or gain < -tail:
                hold.append("Tail budget uncertain")
    if peak is not None:
        peaks = summary.get("peak_bytes")
        value = peaks.get("B") if isinstance(peaks, dict) else None
        if type(value) is not int or value < 0:
            hold.append("Peak bytes unavailable")
        elif value > peak:
            reject.append("Peak budget breached")
    return {
        "verdict": "REJECT" if reject else "HOLD" if hold else "PASS",
        "reasons": reject + hold,
        "unit": a["unit"],
        "scenario": a["scenario"],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("summary", type=Path)
    p.add_argument(
        "--min-gain",
        type=float,
        required=True,
        help="Minimum absolute median improvement",
    )
    p.add_argument(
        "--max-tail", type=float, required=True, help="Maximum absolute p95 degradation"
    )
    p.add_argument("--max-peak-bytes", type=int)
    p.add_argument("--correct", choices=("yes", "no", "unknown"), default="unknown")
    args = p.parse_args()
    try:
        result = evaluate(
            json.loads(args.summary.read_text(encoding="utf-8-sig")),
            args.min_gain,
            args.max_tail,
            args.correct,
            args.max_peak_bytes,
        )
    except (ValueError, OSError, OverflowError, RecursionError) as e:
        p.error(str(e))
    print(json.dumps(result, indent=2))
    raise SystemExit({"PASS": 0, "HOLD": 3, "REJECT": 1}[result["verdict"]])

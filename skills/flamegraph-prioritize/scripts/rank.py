"""Rank independent latency opportunities by estimated cumulative time."""

import argparse
import json
import math
from pathlib import Path


def rank(items):
    if not isinstance(items, list) or not items:
        raise ValueError("Provide an array of opportunities")
    results = []
    seen = set()
    for row in items:
        if not isinstance(row, dict):
            raise TypeError("Expected an object")
        name = row.get("name")
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise ValueError("Use unique nonempty names")
        seen.add(name)
        ms, calls, factor = (row.get(k) for k in ("critical_ms", "calls", "speedup"))
        if not (
            type(calls) is int
            and calls >= 0
            and all(type(x) in (int, float) and math.isfinite(x) for x in (ms, factor))
            and ms >= 0
            and factor > 1
        ):
            raise ValueError(
                "Expected nonnegative critical_ms, integer calls and speedup > 1"
            )
        per_call = ms * (1 - 1 / factor)
        seconds = per_call * calls / 1000
        if not math.isfinite(seconds):
            raise ValueError("Estimate exceeds numeric range")
        results.append({"name": name, "saved_ms": per_call, "seconds": seconds})
    return sorted(results, key=lambda row: -row["seconds"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                rank(json.loads(args.input.read_text(encoding="utf-8-sig"))),
                indent=2,
                allow_nan=False,
            )
        )
    except (OSError, TypeError, ValueError, OverflowError, RecursionError) as e:
        parser.error(str(e))

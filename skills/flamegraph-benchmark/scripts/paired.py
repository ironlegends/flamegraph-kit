"""Describe paired measurements from a local JSON file. No workload execution."""

import argparse
import json
import math
import random
from pathlib import Path
from statistics import median


def require(condition, message):
    if not condition:
        raise ValueError(message)


def label(value):
    return isinstance(value, str) and bool(value.strip())


def validate(data):
    require(isinstance(data, dict), "Expected an object")
    a, b = data.get("before"), data.get("after")
    for side in (a, b):
        require(isinstance(side, dict), "Missing before or after")
        for key in (
            "revision",
            "scenario",
            "platform",
            "mode",
            "unit",
            "metric",
            "better",
        ):
            require(label(side.get(key)), f"Missing label: {key}")
    require(a["better"] in ("higher", "lower"), "Unknown direction")
    require({**a, "revision": None} == {**b, "revision": None}, "Incompatible contexts")
    pairs = data.get("pairs")
    require(isinstance(pairs, list) and pairs, "No paired data")
    seen = set()
    for p in pairs:
        require(isinstance(p, dict), "Expected a pair object")
        require(
            label(p.get("id")) and p["id"] not in seen, "Missing or duplicate pair ID"
        )
        seen.add(p["id"])
        require(p.get("order") in ("AB", "BA"), "Order must be AB or BA")
        for side in ("a", "b"):
            values = p.get(side)
            require(
                isinstance(values, list) and values, "Expected a nonempty sample array"
            )
            require(
                all(
                    type(x) in (int, float) and math.isfinite(x) and x > 0
                    for x in values
                ),
                "Samples must be finite and positive",
            )
        require(len(p["a"]) == len(p["b"]), "Unmatched sample counts within a pair")
    return pairs


def quantiles(pairs, side):
    values = sorted(x for p in pairs for x in p[side])
    return median(values), values[math.ceil(len(values) * 0.95) - 1]


def intervals(pairs):
    # Resample entire pairs. Both variants see exactly the same block indices.
    rng = random.Random(17)
    deltas = [[], []]
    for _ in range(2000):
        sample = rng.choices(pairs, k=len(pairs))
        a, b = quantiles(sample, "a"), quantiles(sample, "b")
        for i in range(2):
            deltas[i].append(b[i] - a[i])
    return [[sorted(d)[k] for k in (49, 1949)] for d in deltas]


def compare(data):
    pairs = validate(data)
    n = len(pairs)
    count = sum(len(p["a"]) for p in pairs)
    warnings = []
    ab = sum(p["order"] == "AB" for p in pairs)
    if ab != n - ab:
        warnings.append("Unbalanced order. Investigate drift and carryover.")
    if n < 8:
        warnings.append("Fewer than eight paired blocks. Descriptive only.")
    if count < 100 or n < 8:
        warnings.append(
            "Tail withheld. Collect more observations and independent blocks."
        )
    ci = intervals(pairs) if n >= 8 else [None, None]
    a, b = quantiles(pairs, "a"), quantiles(pairs, "b")
    direction = 1 if data["before"]["better"] == "higher" else -1
    out = {
        "before": data["before"],
        "after": data["after"],
        "pairs": n,
        "order_AB": ab,
        "samples_per_side": count,
        "warnings": warnings,
        "p95": None,
    }
    if "peak_bytes" in data:
        peaks = data["peak_bytes"]
        require(
            isinstance(peaks, dict)
            and all(type(peaks.get(k)) is int and peaks[k] >= 0 for k in ("A", "B")),
            "Expected nonnegative integer peak bytes for A and B",
        )
        out["peak_bytes"] = {k: peaks[k] for k in ("A", "B")}
    for i, name in enumerate(("p50", "p95")):
        if i and (count < 100 or n < 8):
            continue
        delta = b[i] - a[i]
        gain = direction * (delta / a[i]) * 100
        require(math.isfinite(gain), "Unrepresentable improvement")
        out[name] = {
            "before": a[i],
            "after": b[i],
            "delta": delta,
            "improvement_pct": gain,
            "delta_ci95": ci[i],
        }
        if ci[i] and ci[i][0] <= 0 <= ci[i][1]:
            warnings.append(f"{name} interval includes zero. Direction uncertain.")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.file.read_text(encoding="utf-8-sig"))
        print(json.dumps(compare(data), indent=2, allow_nan=False))
    except (ValueError, OSError, OverflowError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

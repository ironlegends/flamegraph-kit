"""Benchmark exact integer membership with and without a per-request index."""

import argparse
import json
import platform
import statistics
import time
import tracemalloc


def scan(keys, queries):
    return [q for q in queries if q in keys]


def indexed(keys, queries):
    available = set(keys)
    return [q for q in queries if q in available]


def inputs(size):
    keys = list(range(4096))
    queries = [4095] if size == "tiny" else [(i * 137) % 8192 for i in range(256)]
    return keys, queries


def profile(size):
    import cProfile
    import pstats

    args = inputs(size)
    for method in (scan, indexed):
        profiler = cProfile.Profile()
        profiler.enable()
        for _ in range(100):
            method(*args)
        profiler.disable()
        pstats.Stats(profiler).strip_dirs().sort_stats("cumulative").print_stats(5)


def measure(size):
    keys, queries = inputs(size)
    expected = [q for q in queries if 0 <= q < len(keys)]
    methods = {"A": scan, "B": indexed}

    def observe(method):
        start = time.perf_counter_ns()
        got = method(keys, queries)
        elapsed = time.perf_counter_ns() - start
        if got != expected or elapsed <= 0:
            raise RuntimeError("Output mismatch or insufficient timer resolution")
        return elapsed

    for method in methods.values():
        for _ in range(10):
            observe(method)
    pairs = []
    for i in range(20):
        order = "AB" if i % 2 == 0 else "BA"
        p = {"id": str(i + 1), "order": order}
        for key in order:
            p[key.lower()] = [observe(methods[key]) for _ in range(10)]
        pairs.append(p)

    peaks = {}
    for key, method in methods.items():
        samples = []
        for _ in range(11):
            tracemalloc.start()
            try:
                observe(method)
                samples.append(tracemalloc.get_traced_memory()[1])
            finally:
                tracemalloc.stop()
        peaks[key] = statistics.median(samples)
    context = {
        "scenario": f"{size}-{len(keys)}-keys-{len(queries)}-queries",
        "platform": f"{platform.system()} {platform.machine()} "
        f"{platform.python_implementation()} {platform.python_version()}",
        "mode": "warm",
        "unit": "ns",
        "metric": "latency",
        "better": "lower",
    }
    return {
        "before": dict(revision="scan", **context),
        "after": dict(revision="indexed", **context),
        "pairs": pairs,
        "peak_bytes": peaks,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("size", choices=("tiny", "batch"))
    parser.add_argument(
        "--profile", action="store_true", help="Profile separately from timing"
    )
    options = parser.parse_args()
    if options.profile:
        profile(options.size)
    else:
        print(json.dumps(measure(options.size), indent=2))

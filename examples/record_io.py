"""Compare warm buffered file writes, including flush but excluding fsync.

Inputs, file creation, reset, readback and close are outside timing. Each
observation starts with the same empty file. Counts are Python write calls,
not system calls. Flushing to the OS does not guarantee durable storage.
"""

import argparse
import json
import platform
import statistics
import tempfile
import time
import tracemalloc

SIZES = {"small": 16, "large": 4096}
BUFFER_BYTES = 8192
BATCH = 128


def inputs(size):
    return [i.to_bytes(8, "little") * 8 for i in range(SIZES[size])]


def direct(records, write):
    for record in records:
        write(record)


def batched(records, write):
    for start in range(0, len(records), BATCH):
        write(b"".join(records[start : start + BATCH]))


METHODS = {"A": direct, "B": batched}


def run(method, records, write, flush):
    method(records, write)
    flush()


def reset(output):
    output.seek(0)
    output.truncate()


def check(output, expected):
    output.seek(0)
    if output.read() != expected:
        raise RuntimeError("File contents differ from input records")


def verify(output, records):
    expected = b"".join(records)
    calls = {}
    for key, method in METHODS.items():
        reset(output)
        calls[key] = 0

        def counted_write(data, key=key):
            calls[key] += 1
            return output.write(data)

        run(method, records, counted_write, output.flush)
        check(output, expected)
    return calls


def measure(size):
    records = inputs(size)
    expected = b"".join(records)
    with tempfile.TemporaryFile(buffering=BUFFER_BYTES) as output:
        calls = verify(output, records)
        write, flush = output.write, output.flush

        def observe(method):
            reset(output)
            start = time.perf_counter_ns()
            run(method, records, write, flush)
            elapsed = time.perf_counter_ns() - start
            check(output, expected)
            if elapsed <= 0:
                raise RuntimeError("Insufficient timer resolution")
            return elapsed

        for method in METHODS.values():
            for _ in range(10):
                observe(method)
        pairs = []
        for i in range(20):
            order = "AB" if i % 2 == 0 else "BA"
            pair = {"id": str(i + 1), "order": order}
            for key in order:
                pair[key.lower()] = [observe(METHODS[key]) for _ in range(10)]
            pairs.append(pair)

        peaks = {}
        for key, method in METHODS.items():
            samples = []
            for _ in range(11):
                reset(output)
                tracemalloc.start()
                try:
                    run(method, records, write, flush)
                    samples.append(tracemalloc.get_traced_memory()[1])
                finally:
                    tracemalloc.stop()
                check(output, expected)
            peaks[key] = statistics.median(samples)

    context = {
        "scenario": f"{size}-{len(records)}x64B-buffer{BUFFER_BYTES}-flush-no-fsync",
        "platform": f"{platform.system()} {platform.machine()} "
        f"{platform.python_implementation()} {platform.python_version()}",
        "mode": "warm",
        "unit": "ns",
        "metric": "latency",
        "better": "lower",
    }
    return {
        "before": dict(revision="per-record", **context),
        "after": dict(revision=f"batch-{BATCH}", **context),
        "pairs": pairs,
        "peak_bytes": peaks,
        "write_calls": calls,
        "bytes_per_observation": len(expected),
        "failures": 0,  # Any error aborts the run before JSON emission.
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("size", choices=SIZES)
    print(json.dumps(measure(parser.parse_args().size), indent=2))

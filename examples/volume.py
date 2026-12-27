"""Collect 100 paired block totals in ns per workload. Node 22+ required."""

import json
import platform
import runpy
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
records = runpy.run_path(str(HERE / "record_io.py"))
lookup = runpy.run_path(
    str(HERE.parent / "skills/flamegraph-benchmark/scripts/workload.py")
)


def collect(observe):
    for side in ("a", "b"):
        for _ in range(10):
            observe(side)
    blocks = []
    for i in range(100):
        order = "AB" if i % 2 == 0 else "BA"
        pair = {"id": str(i), "order": order}
        for side in order.lower():
            pair[side] = sum(observe(side) for _ in range(100))
        blocks.append(pair)
    return blocks


def membership(size):
    args = lookup["inputs"](size)
    expected = [q for q in args[1] if 0 <= q < len(args[0])]
    methods = {"a": lookup["scan"], "b": lookup["indexed"]}

    def observe(side):
        method = methods[side]
        start = time.perf_counter_ns()
        actual = method(*args)
        elapsed = time.perf_counter_ns() - start
        if actual != expected or elapsed <= 0:
            raise RuntimeError("Invalid membership trial")
        return elapsed

    return collect(observe)


def io_case(size):
    rows = records["inputs"](size)
    expected = b"".join(rows)
    with tempfile.TemporaryFile(buffering=records["BUFFER_BYTES"]) as output:
        write, flush = output.write, output.flush
        run = records["run"]

        def observe(side):
            records["reset"](output)
            method = records["METHODS"][side.upper()]
            start = time.perf_counter_ns()
            run(method, rows, write, flush)
            elapsed = time.perf_counter_ns() - start
            records["check"](output, expected)
            if elapsed <= 0:
                raise RuntimeError("Insufficient timer resolution")
            return elapsed

        return collect(observe)


def main():
    def node(*args):
        return subprocess.run(
            ["node", *args],
            text=True,
            capture_output=True,
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout.strip()

    data = {
        "python": platform.python_version(),
        "node": node("--version"),
        "unit": "ns",
        "observations_per_block_per_side": 100,
        "blocks": {"events": json.loads(node(str(HERE / "events.cjs"), "volume"))},
    }
    for name, case, size in [
        ("io-large", io_case, "large"),
        ("io-small", io_case, "small"),
        ("batch", membership, "batch"),
        ("tiny", membership, "tiny"),
    ]:
        print(name, file=sys.stderr, flush=True)
        data["blocks"][name] = case(size)
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()

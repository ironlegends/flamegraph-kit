"""Measure a fixed local pipeline. No executable workload definitions."""

import argparse
import inspect
import json
import tempfile
import time
import tracemalloc
from collections import Counter
from pathlib import Path


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError
    return dict(pairs)


def load(path):
    if not path.is_file():
        raise ValueError
    with path.open("rb") as stream:
        raw = stream.read(4097)
    if len(raw) > 4096:
        raise ValueError
    config = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if type(config) is not dict or config.keys() != {"rows", "rounds"}:
        raise ValueError
    rows, rounds = config["rows"], config["rounds"]
    if type(rows) is not int or type(rounds) is not int:
        raise ValueError
    if not (10000 <= rows <= 50000 and 5 <= rounds <= 20):
        raise ValueError
    return rows, rounds


def generate(rows):
    return [(n * 2654435761) & 0xFFFFFFFF for n in range(rows)]


def sort(values):
    return sorted(values)


def encode(values):
    return b"".join(value.to_bytes(8, "little") for value in values)


def memory_pass(rows):
    # Keep every result alive through the checkpoint. Restrict the snapshot
    # to these allocation sites so the report contains no profiler frames.
    sites = {}
    for operation in (generate, sort, encode):
        lines, start = inspect.getsourcelines(operation)
        for line in range(start, start + len(lines)):
            sites[line] = operation.__name__
    tracemalloc.start(8)
    try:
        values = generate(rows)
        ordered = sort(values)
        data = encode(ordered)
        snapshot = tracemalloc.take_snapshot()
        if len(data) != 8 * rows:
            raise ValueError
    finally:
        tracemalloc.stop()
    weights = Counter()
    for stat in snapshot.statistics("traceback"):
        frame = stat.traceback[-1]
        if frame.filename == __file__ and frame.lineno in sites:
            label = sites[frame.lineno]
            weights["pipeline;" + label] += stat.size
    return weights


def capture(rows, rounds):
    cpu, wall, io = Counter(), Counter(), Counter()

    def timed(stack, operation, *args):
        start = time.process_time_ns()
        begin = time.perf_counter_ns()
        result = operation(*args)
        elapsed = time.perf_counter_ns() - begin
        cpu["pipeline;" + stack] += time.process_time_ns() - start
        wall["pipeline;" + stack] += elapsed
        return result

    with tempfile.TemporaryFile() as stream:
        for _ in range(rounds):
            values = timed("generate", generate, rows)
            ordered = timed("sort", sort, values)
            data = timed("encode", encode, ordered)
            stream.seek(0)
            count = timed("file;write", stream.write, data)
            stream.seek(0)
            copy = timed("file;read", stream.read, len(data))
            if count != len(data) or copy != data:
                raise ValueError
            io["pipeline;file;write"] += count
            io["pipeline;file;read"] += len(copy)
    if not cpu.total():
        raise ArithmeticError
    return {
        "wall": (+wall, "elapsed ns"),
        "cpu": (+cpu, "CPU ns"),
        "memory": (memory_pass(rows), "live bytes"),
        "io": (io, "logical bytes"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        rows, rounds = load(args.input)
    except (OSError, ValueError, RecursionError):
        parser.error(
            "expected a small JSON object with rows 10000–50000 and rounds 5–20"
        )
    try:
        if args.out.exists():
            raise FileExistsError
        signals = capture(rows, rounds)
        args.out.mkdir(mode=0o700)
        report = {"rows": rows, "rounds": rounds, "memory_rounds": 1}
        for name, (weights, unit) in signals.items():
            report[name] = {"unit": unit, "total": weights.total()}
            with (args.out / (name + ".folded")).open("x", encoding="utf-8") as output:
                for stack, value in sorted(weights.items()):
                    print(stack, value, file=output)
        with (args.out / "report.json").open("x", encoding="utf-8") as output:
            print(json.dumps(report, indent=2), file=output)
    except ArithmeticError:
        parser.error("no measurable CPU ticks, increase the workload")
    except FileExistsError:
        parser.error("choose a new output directory")
    except (OSError, ValueError):
        parser.error("capture failed, check temporary storage and output permissions")


if __name__ == "__main__":
    main()

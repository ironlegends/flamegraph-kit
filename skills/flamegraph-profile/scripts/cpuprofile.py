"""Convert one V8 CPU profile into folded sample counts."""

import argparse
import json
from collections import Counter
from pathlib import Path

MAX_BYTES = 8 * 1024 * 1024


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError
    return dict(pairs)


def identifier(value):
    if type(value) is not int or not 1 <= value <= 2**53 - 1:
        raise ValueError
    return value


def label(frame, number):
    if not isinstance(frame, dict):
        raise TypeError
    name = frame.get("functionName")
    if not isinstance(name, str):
        raise TypeError
    name = name.strip()
    if not name:
        return "(anonymous)"
    if len(name) > 512 or not name.isprintable() or any(c in name for c in "/\\:;"):
        return f"(hidden {number})"
    return name


def tree(nodes):
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= 50000:
        raise ValueError
    names, parents = {}, {}
    for node in nodes:
        if not isinstance(node, dict):
            raise TypeError
        number = identifier(node.get("id"))
        children = node.get("children", [])
        if number in names or not isinstance(children, list):
            raise ValueError
        names[number] = label(node.get("callFrame"), number)
        for child in children:
            if identifier(child) in parents:
                raise ValueError
            parents[child] = number
    if not parents.keys() <= names.keys() or len(names) - len(parents) != 1:
        raise ValueError
    # Check unsampled branches too. A cycle cannot reach a root in 128 steps.
    for number in names:
        for _ in range(128):
            if number not in parents:
                break
            number = parents[number]
        else:
            raise ValueError
    return names, parents


def convert(path):
    if not path.is_file():
        raise ValueError
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError
    profile = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(profile, dict):
        raise TypeError
    names, parents = tree(profile.get("nodes"))
    samples = profile.get("samples")
    if not isinstance(samples, list) or not 1 <= len(samples) <= 1000000:
        raise ValueError

    counts = Counter(identifier(sample) for sample in samples)
    lines = bytearray()
    for number, count in sorted(counts.items()):
        if number not in names:
            raise ValueError
        stack = [names[number]]
        while number in parents:
            number = parents[number]
            stack.append(names[number])
        lines.extend((";".join(reversed(stack)) + f" {count}\n").encode())
        if len(lines) > MAX_BYTES:
            raise ValueError
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        folded = convert(args.source)
    except (ValueError, TypeError, OSError, RecursionError):
        parser.error(
            "expected a bounded V8 CPU profile with one tree and valid sample IDs"
        )
    try:
        with args.out.open("xb") as target:
            target.write(folded)
    except OSError:
        parser.error("choose a new writable output path")


if __name__ == "__main__":
    main()

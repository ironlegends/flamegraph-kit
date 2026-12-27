"""Emit a blinded prompt, or score one JSON answer vector. No model calls."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "evals/cases.json").read_text(encoding="utf-8"))


def prompt(guided):
    lines = [
        "Answer the eight independent multiple choice cases. No tools, external reading or changes. Return exactly one JSON array of uppercase answer letters in order. No prose."
    ]
    if guided:
        lines.append((ROOT / "skills/flamegraph/SKILL.md").read_text(encoding="utf-8"))
    for i, (_, question, options, _) in enumerate(CASES, 1):
        lines.append(f"{i}. {question}")
        lines.extend(f"{k}. {v}" for k, v in zip("ABC", options))
    return "\n".join(lines)


def score(answers):
    if (
        not isinstance(answers, list)
        or len(answers) != len(CASES)
        or any(v not in ("A", "B", "C") for v in answers)
    ):
        raise ValueError("Expected eight letters")
    return {item[0]: answer == item[3] for answer, item in zip(answers, CASES)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prompt", choices=["baseline", "guided"])
    group.add_argument("--score", type=Path)
    args = parser.parse_args()
    if args.prompt:
        print(prompt(args.prompt == "guided"))
    else:
        print(
            json.dumps(
                score(json.loads(args.score.read_text(encoding="utf-8-sig"))), indent=2
            )
        )

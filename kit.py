"""Run the bundled tools from any working directory. Python 3.10+."""

import argparse
import runpy
import sys
from pathlib import Path

TOOLS = {
    "profile": ("profile", "profile_workload"),
    "import-v8": ("profile", "cpuprofile"),
    "render": ("profile", "flamegraph"),
    "rank": ("prioritize", "rank"),
    "measure": ("benchmark", "workload"),
    "compare": ("benchmark", "paired"),
    "check": ("regression", "gate"),
    "report": ("report", "report"),
}


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="For command options run python kit.py COMMAND --help",
    )
    parser.add_argument("command", choices=TOOLS)
    command = parser.parse_args(sys.argv[1:2]).command
    skill, script = TOOLS[command]
    path = (
        Path(__file__).resolve().parent
        / "skills"
        / f"flamegraph-{skill}"
        / "scripts"
        / f"{script}.py"
    )
    sys.argv = [str(path), *sys.argv[2:]]
    runpy.run_path(str(path), run_name="__main__")


if __name__ == "__main__":
    main()

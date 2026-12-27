"""Install all seven Flamegraph Kit skills side by side. Requires Python 3.10+."""

import argparse
import stat
import sys
from pathlib import Path

SOURCE = Path(__file__).absolute().parent / "skills"
SKILLS = (
    "flamegraph",
    "flamegraph-profile",
    "flamegraph-prioritize",
    "flamegraph-optimize",
    "flamegraph-benchmark",
    "flamegraph-regression",
    "flamegraph-report",
)


def mode(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError(f"Refusing link or reparse point: {path}")
    return info.st_mode


def directory_exists(path):
    try:
        kind = mode(path)
    except FileNotFoundError:
        return False
    if not stat.S_ISDIR(kind):
        raise ValueError(f"Expected a directory: {path}")
    return True


def snapshot(root):
    """Read each small skill once, including empty directories."""
    entries = {}

    def visit(folder):
        for path in folder.iterdir():
            kind = mode(path)
            if path.name in {
                "__pycache__",
                ".pytest_cache",
                ".ruff_cache",
                ".mypy_cache",
            }:
                continue
            relative = path.relative_to(root)
            if stat.S_ISDIR(kind):
                entries[relative] = None
                visit(path)
            elif stat.S_ISREG(kind):
                if path.suffix not in {".pyc", ".pyo"}:
                    entries[relative] = path.read_bytes()
            else:
                raise ValueError(f"Unsupported file type: {path}")

    visit(root)
    if not entries.get(Path("SKILL.md")):
        raise ValueError(f"Missing or empty SKILL.md in {root}")
    return entries


def install(dest, check):
    if not directory_exists(SOURCE):
        raise ValueError(f"Missing skills directory: {SOURCE}")
    directory_exists(dest)
    if dest.resolve().is_relative_to(SOURCE.resolve()):
        raise ValueError("Choose a destination outside the source skills directory")

    pending = {}
    for name in SKILLS:
        source = SOURCE / name
        target = dest / name
        if not directory_exists(source):
            raise ValueError(f"Missing bundled skill: {source}")
        expected = snapshot(source)
        if directory_exists(target):
            if snapshot(target) != expected:
                raise ValueError(f"Existing skill differs from checkout: {target}")
        elif check:
            raise ValueError(f"Missing installed skill: {target}")
        else:
            pending[target] = expected

    for target, entries in pending.items():
        target.mkdir(parents=True)
        for relative, content in entries.items():
            path = target / relative
            if content is None:
                path.mkdir()
            else:
                with path.open("xb") as output:
                    output.write(content)
        print(f"Installed {target.name}")
    print(f"All {len(SKILLS)} skills present in {dest}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dest", type=Path, required=True, help="Client skills directory"
    )
    parser.add_argument(
        "--check", action="store_true", help="Verify installed copies without writing"
    )
    args = parser.parse_args()
    try:
        install(args.dest.expanduser(), args.check)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Installation error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

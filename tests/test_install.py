"""Exercise the installer exclusively in temporary directories."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def link_dir(link, target):
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.dest = self.base / "personal skills"
        self.script = ROOT / "install.py"

    def invoke(self, *options, success=True):
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                str(self.script),
                "--dest",
                str(self.dest),
                *options,
            ],
            cwd=self.base,
            capture_output=True,
            check=False,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
        return result

    def checkout(self):
        self.script = self.base / "install.py"
        shutil.copyfile(ROOT / "install.py", self.script)
        return shutil.copytree(ROOT / "skills", self.base / "skills")

    def test_check_never_creates_a_missing_installation(self):
        self.invoke("--check", success=False)
        self.assertFalse(self.dest.exists())

    def test_install_then_check_and_repeat_without_rewriting(self):
        self.invoke()
        self.assertEqual(len(list(self.dest.glob("*/SKILL.md"))), 7)
        script = self.dest / "flamegraph-profile/scripts/flamegraph.py"
        self.assertEqual(
            script.read_bytes(),
            (ROOT / "skills" / script.relative_to(self.dest)).read_bytes(),
        )
        os.utime(script, (1000000000, 1000000000))
        self.invoke("--check")
        self.invoke()
        self.assertEqual(script.stat().st_mtime, 1000000000)

    def test_late_conflict_blocks_all_copies(self):
        edited = self.dest / "flamegraph-report/SKILL.md"
        edited.parent.mkdir(parents=True)
        edited.write_bytes(b"local")
        self.invoke(success=False)
        self.assertEqual(list(self.dest.iterdir()), [edited.parent])
        self.assertEqual(edited.read_bytes(), b"local")

    def test_local_additions_are_preserved_and_reported(self):
        self.invoke()
        extra = self.dest / "flamegraph/notes"
        extra.write_bytes(b"local")
        self.invoke("--check", success=False)
        self.invoke(success=False)
        self.assertEqual(extra.read_bytes(), b"local")

    def test_omit_python_caches(self):
        source = self.checkout()
        cache = source / "flamegraph/__pycache__"
        cache.mkdir(exist_ok=True)
        (cache / "test.pyc").write_bytes(b"cache")
        self.invoke()
        self.assertFalse((self.dest / "flamegraph/__pycache__").exists())

    def test_source_link_rejected_before_copy(self):
        source = self.checkout()
        link_dir(source / "flamegraph-report/linked", self.base)
        self.invoke(success=False)
        self.assertFalse(self.dest.exists())

    def test_destination_skill_link_rejected_even_if_identical(self):
        source = self.checkout()
        self.dest.mkdir()
        link_dir(self.dest / "flamegraph-report", source / "flamegraph-report")
        self.invoke(success=False)
        self.assertFalse((self.dest / "flamegraph").exists())

    def test_refuse_installation_inside_source(self):
        self.dest = self.checkout() / "flamegraph/nested"
        self.invoke(success=False)
        self.assertFalse(self.dest.exists())

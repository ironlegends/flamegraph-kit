import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/flamegraph-profile"


class ProfileTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "data"
        self.out = self.root / "out"

    def cli(self, name, *args, ok=True):
        script = SKILL / "scripts" / (name + ".py")
        self.assertTrue(script.is_file(), name)
        result = subprocess.run(
            [sys.executable, "-I", "-B", script, *args, "--out", self.out],
            capture_output=True,
            check=False,
            timeout=30,
            cwd=self.root,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
        self.assertNotIn(str(self.root).encode(), result.stderr)

    def test_capture_measures_all_three_signals(self):
        self.cli("profile_workload", "--input", SKILL / "examples/workload.json")
        report = json.loads((self.out / "report.json").read_bytes())
        self.assertEqual(report["io"]["total"], 2 * 20000 * 8 * 8)
        for key, unit in (
            ("wall", "elapsed ns"),
            ("cpu", "CPU ns"),
            ("memory", "live bytes"),
            ("io", "logical bytes"),
        ):
            lines = (self.out / (key + ".folded")).read_text().splitlines()
            self.assertTrue(lines)
            if key == "wall":
                self.assertEqual(len(lines), 5)
            if key == "memory":
                self.assertTrue(any("pipeline;sort " in line for line in lines))
            self.assertEqual(report[key]["unit"], unit)
            total = 0
            for line in lines:
                stack, count = line.rsplit(" ", 1)
                self.assertIn(";", stack)
                self.assertNotIn(str(self.root), stack)
                self.assertGreater(int(count), 0)
                total += int(count)
            self.assertEqual(total, report[key]["total"])

    def test_reject_invalid_fixture_before_creating_output(self):
        for bad in [
            '"rows":true',
            '"rows":1e30',
            '"rows":20000,"exec":"cmd"',
            '"rows":1,"rows":20000',
        ]:
            self.source.write_text("{" + bad + ',"rounds":8}')
            self.cli("profile_workload", "--input", self.source, ok=False)
            self.assertFalse(self.out.exists())

    def test_svg_self_weight_duplicates_and_escaping(self):
        self.source.write_text(
            "main 4\nmain;read & <script> 1\nmain;read & <script> 3\n"
        )
        self.cli("flamegraph", self.source, "--unit", "CPU ns")
        doc = ET.parse(self.out)
        frames = doc.findall(".//{*}g")
        self.assertEqual(len(frames), 2)
        self.assertIsNone(doc.find(".//{*}script"))
        self.assertIn("read & <script>", "".join(doc.getroot().itertext()))
        self.assertIn("8 CPU ns", "".join(doc.getroot().itertext()))
        widths = sorted(float(g.find("{*}rect").get("width")) for g in frames)
        self.assertEqual(widths[0] * 2, widths[1])
        before = self.out.read_bytes()
        self.cli("flamegraph", self.source, ok=False)
        self.assertEqual(self.out.read_bytes(), before)

    def test_reject_invalid_folded(self):
        for bad in [
            "",
            "a -1",
            "a 0",
            "x; 5",
            "x;j\x00 1",
            "a;" * 128 + "x 1",
            "a 1.5",
        ]:
            self.source.write_bytes(bad.encode())
            self.cli("flamegraph", self.source, ok=False)
            self.assertFalse(self.out.exists())

    def test_path_labels_are_aliased(self):
        self.source.write_text(
            "main;/home/private/run.py 2\nmain;C:\\private\\run.py 3\nmain;[path 1] 5\n"
        )
        self.cli("flamegraph", self.source)
        self.assertNotIn(b"private", self.out.read_bytes())
        self.assertEqual(len(ET.parse(self.out).findall(".//{*}g")), 4)

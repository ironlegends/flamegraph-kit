import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/flamegraph-profile/scripts"


def node(number, name, *children):
    return {
        "id": number,
        "callFrame": {"functionName": name, "url": "file:///private"},
        "children": list(children),
    }


class V8ImportTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "sample.cpuprofile"
        self.out = self.root / "result.folded"

    def convert(self, nodes, samples, valid=False):
        self.source.write_text(
            json.dumps(
                {"nodes": nodes, "samples": samples, "timeDeltas": [10, 400, 20]}
            )
        )
        script = SCRIPTS / "cpuprofile.py"
        self.assertTrue(script.exists())
        run = subprocess.run(
            [sys.executable, "-I", "-B", script, self.source, "--out", self.out],
            cwd=self.root,
            check=False,
            capture_output=True,
            timeout=15,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.assertEqual(run.returncode, 0 if valid else 2, run.stderr)
        self.assertNotIn(str(self.root).encode(), run.stderr)

    def test_counts_observed_ids_including_parent_self_samples(self):
        self.convert(
            [node(8, "parse"), node(12, "(root)", 4), node(4, "load", 8)],
            [8, 4, 8],
            True,
        )
        self.assertEqual(
            set(self.out.read_text().splitlines()),
            {"(root);load 1", "(root);load;parse 2"},
        )
        self.convert([node(1, "replacement")], [1])
        self.assertNotIn("replacement", self.out.read_text())

    def test_omit_urls_and_prevent_frame_injection(self):
        self.convert(
            [
                node(1, "", 2, 3, 4),
                node(2, "https://private"),
                node(3, "C:\\private"),
                node(4, "x;y\nz"),
            ],
            [2, 3, 4],
            True,
        )
        lines = self.out.read_text().splitlines()
        self.assertNotIn("private", "".join(lines))
        self.assertEqual(sum(int(s.rsplit(" ", 1)[1]) for s in lines), 3)
        self.assertTrue(all(line.count(";") == 1 for line in lines))

    def test_invalid_tree_and_sample_ids(self):
        for nodes, samples in [
            ([node(1, "a"), node(1, "b")], [1]),
            ([node(1, "a", 2), node(2, "b", 1)], [1]),
            ([node(1, "a"), node(2, "b", 2)], [1]),
            ([node(1, "a", 2, 3), node(2, "b", 3), node(3, "c")], [1]),
            ([node(1, "a", 2)], [1]),
            ([node(1, "a")], [True]),
            ([node(1, "a")], [2]),
            ([node(1, "a")], []),
            ([node(1, "a")], None),
            ([node(n, "x", n + 1) for n in range(1, 129)] + [node(129, "leaf")], [129]),
        ]:
            with self.subTest(nodes=len(nodes), samples=samples):
                self.convert(nodes, samples)
                self.assertFalse(self.out.exists())

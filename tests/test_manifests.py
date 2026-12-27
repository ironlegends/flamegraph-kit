"""Offline distribution checks. Client-specific validators run separately."""

import json
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_manifest(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class ManifestTests(unittest.TestCase):
    def test_shared_identity_and_version(self):
        portable = read_manifest("plugin.json")
        self.assertEqual(portable["name"], "flamegraph-kit")
        self.assertRegex(portable["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(portable["license"], "MIT")
        self.assertEqual(
            portable["$schema"],
            "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        )
        for path in (
            ".cursor-plugin/plugin.json",
            ".claude-plugin/plugin.json",
            ".antigravity-plugin/plugin.json",
        ):
            with self.subTest(path=path):
                client = read_manifest(path)
                for key in ("name", "version", "license", "author", "repository"):
                    self.assertEqual(client[key], portable[key])
        self.assertEqual(
            read_manifest("gemini-extension.json"),
            {key: portable[key] for key in ("name", "version")},
        )

    def test_catalogs_resolve_the_same_package(self):
        claude = read_manifest(".claude-plugin/marketplace.json")
        codex = read_manifest(".agents/plugins/marketplace.json")
        self.assertEqual(claude["name"], codex["name"])
        (claude_entry,) = claude["plugins"]
        (codex_entry,) = codex["plugins"]
        self.assertEqual(codex_entry["source"]["source"], "local")
        self.assertEqual(codex_entry["policy"]["installation"], "AVAILABLE")
        for entry, source in (
            (claude_entry, claude_entry["source"]),
            (codex_entry, codex_entry["source"]["path"]),
        ):
            self.assertTrue(source.startswith("./"))
            self.assertEqual((ROOT / source).resolve(), ROOT)
            self.assertEqual(entry["name"], read_manifest("plugin.json")["name"])
            self.assertNotEqual(entry["name"], codex["name"])

    def test_packaged_icons(self):
        portable = read_manifest("plugin.json")
        interface = portable["extensions"]["com.openai"]["interface"]
        claude_icon = read_manifest(".claude-plugin/plugin.json")["icon"]
        cursor_logo = read_manifest(".cursor-plugin/plugin.json")["logo"]
        google = read_manifest(".antigravity-plugin/plugin.json")
        self.assertTrue(google["suggestedPrompts"])
        for relative in (claude_icon, cursor_logo, google["logo"], interface["logo"]):
            path = (ROOT / relative).resolve()
            self.assertTrue(path.is_relative_to(ROOT / "assets"))
            self.assertTrue(path.is_file(), relative)
        png = (ROOT / claude_icon).read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", png[16:24])
        self.assertEqual(width, height)
        self.assertTrue(512 <= width <= 2048)
        self.assertLess(len(png), 2_000_000)

    def test_discoverable_skills(self):
        expected = {
            "flamegraph",
            "flamegraph-profile",
            "flamegraph-prioritize",
            "flamegraph-optimize",
            "flamegraph-benchmark",
            "flamegraph-regression",
            "flamegraph-report",
        }
        files = list((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual({file.parent.name for file in files}, expected)
        for file in files:
            with self.subTest(skill=file.parent.name):
                start, frontmatter, _ = file.read_text(encoding="utf-8").split("---", 2)
                self.assertEqual(start, "")
                self.assertIn(f"name: {file.parent.name}", frontmatter.splitlines())
                self.assertRegex(frontmatter, r"(?m)^description: \S")

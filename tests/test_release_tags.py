"""Release policy checks without Git tags, network access or registry writes."""

from pathlib import Path
import runpy
import unittest

release_rules = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/release-tags.py"))["release_rules"]


class ReleaseTagTests(unittest.TestCase):
    def test_fork_release_does_not_move_numeric_aliases(self):
        self.assertEqual(release_rules("v1.0.0-sg.1", "## Unreleased\n## [1.0.0-sg.1]\n"), [
            "type=raw,value=1.0.0-sg.1", "type=raw,value=latest",
        ])

    def test_numeric_release_preserves_all_aliases(self):
        self.assertEqual(release_rules("v2.4.6", "## [2.4.6] - 2026-01-01"), [
            "type=raw,value=2.4.6", "type=raw,value=latest",
            "type=raw,value=2.4", "type=raw,value=2",
        ])

    def test_rejects_other_tag_formats(self):
        for tag in ("main", "1.0.0", "v01.0.0", "v1.0.0-rc.1", "v1.0.0-sg.0",
                    "v1.0.0-sg.01", "v1.0.0-sg.1+meta", "v1.0.0-sg.1\nlatest"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                release_rules(tag, f"## [{tag[1:]}]")

    def test_rejects_missing_stale_or_duplicate_baseline(self):
        for changes in ("## Unreleased", "## [2.0.0]\n## [1.0.0]", "## [1.0.0]\n## [1.0.0]"):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                release_rules("v1.0.0", changes)

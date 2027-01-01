"""Check real markers and source changes in a private fixture."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import freshness
import project_docs


class TestProfile(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(freshness.check(), 0)

    def missing(self, area):
        path, snippets, _, _ = project_docs.RULES[area]
        with TemporaryDirectory() as scratch:
            variant = Path(scratch) / "source.txt"
            variant.write_text(freshness.read(path).replace(snippets[0], "REMOVED"))
            with patch.object(project_docs, "read", side_effect=lambda p:
                              variant.read_text() if p == path else freshness.read(p)):
                with self.assertRaisesRegex(ValueError, "no longer matches"):
                    project_docs.facts()

    def test_api_changed(self):
        self.missing("api")

    def test_user_action_changed(self):
        self.missing("guides")

    def test_ops_changed(self):
        self.missing("ops")

    def test_stale_handbook(self):
        for area in freshness.PAGES:
            target = freshness.section(area)
            stale = freshness.read(target).replace(freshness.START, freshness.START + "stale")
            original = freshness.read
            with patch.object(freshness, "read", side_effect=lambda p:
                              stale if Path(p) == target else original(p)):
                with self.assertRaisesRegex(ValueError, "implementation differs"):
                    freshness.check()


if __name__ == "__main__":
    unittest.main()

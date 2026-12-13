import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import check_pilot_docs as docs


class DocsTests(unittest.TestCase):
    def test_relative_existing_and_broken_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            file = root / "guide.md"
            file.write_text("# Первый шаг\n", encoding="utf-8")
            self.assertEqual(docs.resolve(root, file, "guide.md#первый-шаг"), "guide.md")
            for broken in ("lost.md", "guide.md#missing", "../escape.md"):
                with self.assertRaises(ValueError):
                    docs.resolve(root, file, broken)

    def test_missing_switch_or_pair(self):
        ru, en = docs.INDEXES
        row = "| [RU](INDEX.ru.md) | [EN](INDEX.en.md) |"
        pages = {ru: row, en: row}
        with patch.object(docs, "SHARED", set()):
            self.assertEqual(docs.check_pairs(pages, {ru: {en}, en: {ru}}), (1, 0))
            with self.assertRaises(ValueError):
                docs.check_pairs(pages, {ru: {en}, en: set()})
            with self.assertRaises(ValueError):
                docs.check_pairs({**pages, "extra.md": ""}, {ru: {en}, en: {ru}})
            with self.assertRaises(ValueError):
                docs.check_pairs({ru: row, en: ""}, {ru: {en}, en: {ru}})

    def test_skip_code_blocks_and_check_reference_definitions(self):
        self.assertEqual(docs.links("[one](a.md)\n```sh\n[x](skip.md)\n```\n[ref]: b.md"),
                         ["a.md", "b.md"])

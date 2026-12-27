import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.sort_catalog import sort_catalog
from scripts.validate_catalog import validate

ROOT = Path(__file__).resolve().parents[1]


class SortCatalogTests(unittest.TestCase):
    def test_sections_and_curated_order(self):
        original = (
            "# Catalog\n\n## Classic & everyday flavors\n"
            "- [ ] Original\n- [ ] Golden\n"
            "## Cookie & filling variations\n- [ ] Mega Stuf\n- [ ] Double Stuf\n"
            "## Seasonal & limited editions\n- [ ] Zebra\n- [ ] apple\n"
            "## Collaborations\n- [ ] Zebra\n- [ ] Apple\n"
            "## International & regional flavors\n- [ ] Wasabi — China\n- [ ] Apple — Japan\n"
            "---\nFooter\n"
        )
        expected = original.replace("- [ ] Zebra\n- [ ] apple", "- [ ] apple\n- [ ] Zebra")
        expected = expected.replace("- [ ] Zebra\n- [ ] Apple", "- [ ] Apple\n- [ ] Zebra")
        expected = expected.replace("- [ ] Wasabi — China\n- [ ] Apple — Japan",
                                    "- [ ] Apple — Japan\n- [ ] Wasabi — China")
        self.assertEqual(sort_catalog(original), expected)

    def test_checked_states_and_continuations(self):
        original = ("## Seasonal & limited editions\nSources: example\n\n"
                    "- [x] Zebra — 2025\n  Source: [Z](https://example.com/z)\n"
                    "\n- [X] Apple — Japan — 2019\n  Personal note: delicious\n"
                    "- [ ] Banana\n---\nFooter")
        expected = ("## Seasonal & limited editions\nSources: example\n\n"
                    "- [X] Apple — Japan — 2019\n  Personal note: delicious\n"
                    "\n- [ ] Banana\n- [x] Zebra — 2025\n  Source: [Z](https://example.com/z)\n"
                    "---\nFooter")
        self.assertEqual(sort_catalog(original), expected)
        self.assertEqual(sort_catalog(expected), expected)

    def test_legacy_inline_source(self):
        original = ("## Seasonal & limited editions\n"
                    "- [ ] Fruit Punch — 2014\n"
                    "- [ ] Frosted Sprinkle — 2023 · [source](https://example.com/frosted)\n")
        expected = ("## Seasonal & limited editions\n"
                    "- [ ] Frosted Sprinkle — 2023\n"
                    "  Source: [source](https://example.com/frosted)\n"
                    "- [ ] Fruit Punch — 2014\n")
        self.assertEqual(sort_catalog(original), expected)
        self.assertEqual(validate(expected, ROOT)[0], [])

    def test_region_metadata_and_stable_equal_names(self):
        original = ("## International & regional flavors\n"
                    "- [ ] Wasabi — China — 2018\n"
                    "- [ ] Apple — Japan — 2024\n"
                    "- [ ] apple — China — 2019\n")
        self.assertEqual(sort_catalog(original),
                         "## International & regional flavors\n"
                         "- [ ] Apple — Japan — 2024\n"
                         "- [ ] apple — China — 2019\n"
                         "- [ ] Wasabi — China — 2018\n")

    def test_unicode_normalization_and_crlf(self):
        original = "## Collaborations\r\n- [ ] Zebra\r\n- [ ] Ａpple\r\n"
        self.assertEqual(sort_catalog(original),
                         "## Collaborations\r\n- [ ] Ａpple\r\n- [ ] Zebra\r\n")

    def test_cli_check_does_not_write_and_formatter_is_idempotent(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "flavors.md"
            original = b"## Collaborations\n- [ ] Zebra\n- [ ] Apple"
            path.write_bytes(original)
            cmd = [sys.executable, str(ROOT / "scripts/sort_catalog.py"), "--path", str(path)]
            self.assertEqual(subprocess.run(cmd + ["--check"], capture_output=True).returncode, 1)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(path.read_bytes(), b"## Collaborations\n- [ ] Apple\n- [ ] Zebra")
            self.assertEqual(subprocess.run(cmd + ["--check"], capture_output=True).returncode, 0)
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

    def test_symlink_rejected(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "target.md"
            target.write_text("unchanged", encoding="utf-8")
            path = Path(tmp) / "flavors.md"
            path.symlink_to(target)
            cmd = [sys.executable, str(ROOT / "scripts/sort_catalog.py"), "--path", str(path)]
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(target.read_text(encoding="utf-8"), "unchanged")


if __name__ == "__main__":
    unittest.main()

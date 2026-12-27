import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.validate_catalog import validate


class CatalogTests(unittest.TestCase):
    def check(self, entries, category="Seasonal & limited editions", source=True):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            links = "Sources: [Source](https://example.com/oreo)." if source else ""
            text = f"# Catalog\n\n## {category}\n\n{links}\n\n{entries}\n"
            return validate(text, root)[0]

    def test_valid(self):
        self.assertEqual(self.check("- [ ] Apple — 2020\n- [ ] Banana — China — 2024"), [])

    def test_checked(self):
        self.assertTrue(any("unchecked" in e for e in self.check("- [x] Apple")))

    def test_duplicate_despite_year_case_or_us_alias(self):
        self.assertTrue(any("Duplicate" in e for e in self.check("- [ ] Apple — 2020\n- [ ] apple — USA — 2024")))

    def test_distinct_region(self):
        self.assertEqual(self.check("- [ ] Apple\n- [ ] Apple — China"), [])

    def test_bad_order(self):
        self.assertTrue(any("alphabetical" in e for e in self.check("- [ ] Banana\n- [ ] Apple")))

    def test_curated_order(self):
        self.assertEqual(self.check("- [ ] Original\n- [ ] Golden", "Classic & everyday flavors"), [])

    def test_missing_source(self):
        self.assertTrue(any("source link" in e for e in self.check("- [ ] Apple", source=False)))

    def test_bad_metadata(self):
        self.assertTrue(any("year" in e.lower() for e in self.check("- [ ] Apple — China — unknown")))

    def test_missing_local_link(self):
        self.assertTrue(any("does not exist" in e for e in self.check("- [ ] Apple\n[Notes](missing.md)")))


if __name__ == "__main__":
    unittest.main()

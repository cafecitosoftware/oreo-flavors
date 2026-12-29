import copy
import csv
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from scripts.catalog_data import (
    ROOT, ordered_flavors, read_json, render_csv, render_markdown, validate,
)
from scripts.generate_catalog import generate


class CanonicalCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = read_json(ROOT / "data/flavors.json")
        cls.schema = read_json(ROOT / "data/flavors.schema.json")

    def setUp(self):
        self.data = copy.deepcopy(self.catalog)

    def test_valid_catalog_and_exports(self):
        self.assertEqual(validate(self.data, self.schema), [])
        self.assertEqual(generate(check=True), [])
        self.assertEqual(render_markdown(self.data).count("\n- [ ] "), len(self.data["flavors"]))
        rows = list(csv.DictReader(io.StringIO(render_csv(self.data))))
        self.assertEqual(len(rows), len(self.data["flavors"]))
        categories = {c["id"]: c for c in self.data["categories"]}
        for entry, row in zip(self.data["flavors"], rows):
            self.assertEqual(row["id"], entry["id"])
            self.assertEqual(row["name"], entry["name"])
            self.assertEqual(json.loads(row["references"]), entry["references"])
            self.assertEqual(json.loads(row["category_references"]), categories[entry["category"]]["references"])
            self.assertEqual(row["release_year"], "" if entry["release_year"] is None else str(entry["release_year"]))

    def test_schema_rejects_missing_fields_and_personal_data(self):
        del self.data["flavors"][0]["release_year"]
        self.data["flavors"][1]["tried"] = True
        errors = validate(self.data, self.schema)
        self.assertTrue(any("release_year" in e for e in errors))
        self.assertTrue(any("tried" in e for e in errors))

    def test_duplicate_id_and_flavor_market(self):
        self.data["flavors"].append(copy.deepcopy(self.data["flavors"][0]))
        errors = validate(self.data, self.schema, check_order=False)
        self.assertTrue(any("duplicate stable ID" in e for e in errors))
        self.assertTrue(any("duplicate flavor/market" in e for e in errors))

    def test_same_flavor_different_market_is_distinct(self):
        entry = copy.deepcopy(self.data["flavors"][0])
        entry.update(id="oreo-test-market-jp", country="JP", market="Japan")
        self.data["flavors"].append(entry)
        self.assertEqual(validate(self.data, self.schema, check_order=False), [])

    def test_normalized_duplicate_name_is_rejected(self):
        entry = copy.deepcopy(self.data["flavors"][0])
        entry.update(id="oreo-test-duplicate", name=entry["name"].upper(), release_year=2020)
        self.data["flavors"].append(entry)
        self.assertTrue(any("duplicate flavor/market" in e for e in validate(self.data, self.schema, check_order=False)))

    def test_new_legacy_reference_not_allowed_against_baseline(self):
        entry = copy.deepcopy(self.data["flavors"][0])
        entry.update(id="oreo-test-new-us", name="Test new flavor", references=[], reference_scope="legacy-category")
        self.data["flavors"].append(entry)
        self.assertTrue(any("individual references" in e for e in validate(self.data, self.schema, check_order=False, baseline=self.catalog)))

    def test_existing_entry_reference_required(self):
        entry = next(f for f in self.data["flavors"] if f["reference_scope"] == "entry")
        entry["references"] = []
        self.assertTrue(validate(self.data, self.schema))
        entry["reference_scope"] = "legacy-category"
        self.assertTrue(any("individual references" in e for e in validate(self.data, self.schema, baseline=self.catalog)))

    def test_stable_id_rename_rejected(self):
        self.data["flavors"][0]["id"] = "oreo-new-id-us"
        self.assertTrue(any("preserve existing stable ID" in e for e in validate(self.data, self.schema, baseline=self.catalog)))

    def test_name_correction_keep_id(self):
        self.data["flavors"][0]["name"] = "Original corrected name"
        self.assertEqual(validate(self.data, self.schema, baseline=self.catalog), [])

    def test_ordering(self):
        rows = self.data["flavors"]
        seasonal = [i for i, f in enumerate(rows) if f["category"] == "seasonal-limited"]
        a, b = seasonal[:2]
        rows[a], rows[b] = rows[b], rows[a]
        self.assertTrue(any("order" in e for e in validate(self.data, self.schema)))
        self.data["flavors"] = ordered_flavors(self.data)
        self.assertEqual(validate(self.data, self.schema), [])

    def test_invalid_source_url(self):
        entry = next(f for f in self.data["flavors"] if f["references"])
        entry["references"][0]["url"] = "https://user:password@example.org"
        self.assertTrue(any("invalid public source URL" in e for e in validate(self.data, self.schema)))

    def test_checked_fork_and_stale_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(ROOT / "data", root / "data")
            shutil.copy(ROOT / "flavors.md", root / "flavors.md")
            md = root / "flavors.md"
            csv_path = root / "data/flavors.csv"
            csv_path.write_text("stale", encoding="utf-8")
            self.assertTrue(any("stale" in e for e in generate(root, check=True)))
            self.assertEqual(csv_path.read_text(), "stale")
            checked = md.read_text().replace("- [ ] Original", "- [x] Original", 1)
            md.write_text(checked, encoding="utf-8")
            self.assertTrue(any("checkmarks" in e for e in generate(root)))
            self.assertEqual(md.read_text(), checked)
            self.assertEqual(csv_path.read_text(), "stale")
            md.write_text(render_markdown(self.catalog), encoding="utf-8")
            self.assertEqual(generate(root), [])
            self.assertEqual(generate(root, check=True), [])

    def test_duplicate_json_keys_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text('{"name":"one","name":"two"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
                read_json(path)


if __name__ == "__main__":
    unittest.main()

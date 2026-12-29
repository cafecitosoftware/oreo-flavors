import copy
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from scripts.prepare_kaggle_dataset import ROOT, EXPECTED, digest, inventory, prepare
from scripts.verify_kaggle_download import verify, verify_public_files


class KagglePackageTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((ROOT / "data/flavors.json").read_text())

    def test_allowlisted_reproducible_package_and_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            package = root / "package"
            commit = "a" * 40
            prepare(ROOT, package, commit, "2026-12-28T12:00:00-05:00")
            self.assertEqual({f.name for f in package.iterdir()}, EXPECTED)
            self.assertEqual((ROOT / "LICENSE").read_bytes(), (package / "LICENSE").read_bytes())
            self.assertEqual((ROOT / "data/flavors.csv").read_bytes(), (package / "flavors.csv").read_bytes())
            self.assertEqual((ROOT / "data/flavors.json").read_bytes(), (package / "flavors.json").read_bytes())
            version = json.loads((package / "version.json").read_text())
            self.assertEqual(version["source_commit"], commit)
            self.assertEqual(version["record_count"], len(self.catalog["flavors"]))
            for name, sha in version["files_sha256"].items():
                self.assertEqual(sha, digest(package / name))
            archive = root / "test.zip"
            with ZipFile(archive, "w") as z:
                for path in package.iterdir():
                    if path.name != "dataset-metadata.json":
                        z.write(path, path.name)
            self.assertTrue(verify(package, archive))
            names = EXPECTED - {"dataset-metadata.json"}
            def mock_fetch(url, limit):
                if "/view/" in url:
                    return b'{"isPrivate":false}'
                if "/list/" in url:
                    return json.dumps({"datasetFiles": [{"name": name} for name in names]}).encode()
                return (package / url.rsplit("/", 1)[-1]).read_bytes()
            self.assertTrue(verify_public_files(package, mock_fetch))
            def private_fetch(url, limit):
                return b'{"isPrivate":true}'
            self.assertFalse(verify_public_files(package, private_fetch))
            with ZipFile(archive, "a") as z:
                z.writestr("private.txt", "unexpected")
            self.assertFalse(verify(package, archive))
            with self.assertRaises(FileExistsError):
                prepare(ROOT, package, commit, "2026-12-28T12:00:00-05:00")

    def test_source_inventory_retains_scope(self):
        expected = {r["url"] for entry in self.catalog["categories"] + self.catalog["flavors"] for r in entry["references"]}
        found = inventory(self.catalog)
        self.assertEqual({row["url"] for row in found}, expected)
        self.assertTrue(all(row["titles"] and (row["category_ids"] or row["record_ids"]) for row in found))

    def test_reject_credential_bearing_source(self):
        catalog = copy.deepcopy(self.catalog)
        catalog["categories"][0]["references"].append({"title": "private", "url": "https://example.org?token=secret"})
        with self.assertRaises(ValueError):
            inventory(catalog)


if __name__ == "__main__":
    unittest.main()

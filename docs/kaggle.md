# Kaggle dataset distribution

GitHub remains the single source of truth. Kaggle distributes read-only, versioned snapshots for analytics, not tasting progress.

## Release and licensing review

The initial release review covers the structured catalog snapshot approved by the maintainer in `kaggle/initial-publication.json`. The maintainer confirmed the right to redistribute the compilation and contributor material under the existing MIT terms. No relicensing occurs. The package preserves the MIT notice, separately explains third-party exclusions in [LICENSE-DATA.md](../LICENSE-DATA.md), and sets Kaggle's license to **Other (specified in description)** so its description states MIT. Product and brand names are factual identifiers, not an endorsement or trademark license.

The reviewed snapshot contains 130 factual flavor/market records across five collections, 53 unique source URLs, 63 records with individual references and 67 legacy category-only references. Sources include manufacturer, retail, editorial and community references. The schema, generated CSV, and inventory were checked; the package excludes packaging, logos, photographs, article bodies, user tasting records and credentials. Reference titles and URLs are retained only as citations. Individual facts are different from protected original expression or original database compilation; source-link availability alone cannot establish redistribution rights. This is a packaging/source-scope review and a maintainer rights confirmation, not independent legal clearance of every external source. See the [US Copyright Office database guidance](https://www.copyright.gov/register/tx-databases.html) and [Kaggle terms](https://www.kaggle.com/terms).

For later releases, review new or changed entries and source terms before confirming the publishing workflow. Don't include full source text, protected images, unlicensed bulk copies or private data. Leave uncertain dates and availability unknown.

## Published version 1

The initial public release is version 1, sourced from commit `44eedcaab5fe8494111380be21de4324355d05f1`. All nine listed files were downloaded anonymously and compared byte-for-byte to that prepared snapshot, including its version manifest. Kaggle's aggregate ZIP endpoint returned HTTP 404 even while the version was Ready; the publishing workflow now supports individual-file verification as a fallback. The existing release was not recreated.

## Prepare locally

From a clean committed checkout:

```sh
python -m pip install -r requirements-dev.txt
python scripts/prepare_kaggle_dataset.py --output dist/kaggle
```

The directory must not exist. The script validates the canonical JSON and generated exports, includes only documented files, retains sources with a machine-readable source inventory, and records the exact Git commit, commit timestamp, record count and SHA-256 checksums in version.json. It never uploads. Each PR runs the same package validation and produces a short-lived Actions artifact without release credentials.

## Publish a version

The public dataset is [Oreo Flavors Around the World](https://www.kaggle.com/datasets/bertcafecito/oreo-flavors). The initial publication is explicitly approved and bound to the SHA-256 of the reviewed catalog in the initial-publication manifest. Merging that manifest to main triggers **one initial public create**. Do not modify the manifest to publish new versions.

Configure the Kaggle API token as the GitHub Actions repository secret `KAGGLE_API_TOKEN` (never put the token in a file or commit). Only the trusted main publishing job receives it.

For future releases:

1. Review changes and source attribution, merge the catalog changes into main, and ensure catalog checks pass.
2. Open **Actions → Kaggle dataset → Run workflow** on main.
3. Choose `version`, check the rights confirmation, add concise release notes, and run. Use `package` without confirmation to generate an artifact only.
4. The job publishes all approved files with Kaggle's tabular-conversion disabled and compares the anonymous public ZIP or each individual public file and listing byte-for-byte with the package. Do not rerun `create-public` after a successful creation. If upload succeeds but verification times out, inspect the dataset and processing status before retrying.
5. Kaggle keeps the release history; version.json ties every release to its GitHub snapshot.

Package and publishing commands use the [Kaggle CLI documentation](https://github.com/Kaggle/kaggle-cli/blob/main/docs/datasets.md). No automatic updates are published for ordinary merges, scheduled jobs, or pull requests. The project README and website link to the public dataset.

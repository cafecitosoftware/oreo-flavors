# Oreo flavor catalog data dictionary

The canonical source of truth is [data/flavors.json](../data/flavors.json), validated by [data/flavors.schema.json](../data/flavors.schema.json) (JSON Schema Draft 2020-12). The root object has `schema_version` (currently 1), `categories` (five ordered category records), and `flavors` (the ordered records). This is an independent, fan-maintained catalog, not an official product registry or a guarantee of availability.

## Flavor fields

Every field is present. `null` means unknown or not documented (including no documented collaboration); never guess. A release year is a documented release or rerelease, not necessarily the first release. `status` remains `unknown` unless credible evidence establishes availability or discontinuation.

| Field | Type | Meaning |
| --- | --- | --- |
| id | string | Stable permanent ID; unique across the catalog. Suggested initial form: oreo-name-slug-country. Never rename or reuse an ID. |
| name | string | Display name, including distinguishing product details where applicable. |
| category | string | One of the five category IDs below. |
| country | string or null | Two-letter uppercase ISO country code when the country is known; null for an unknown or non-country market. |
| market | string or null | Human-readable market or region, e.g. United States, China, or Europe; null when unknown. |
| release_year | integer or null | Documented release year (not guaranteed first release). |
| status | enum | available, discontinued, unknown. A listing without confirmed availability does not establish available status. |
| cookie | string or null | Documented wafer, format or cookie characteristics. |
| filling | string or null | Documented filling characteristics. |
| collaboration | string or null | Documented collaboration partner. |
| references | array | Individual evidence, each object with title and public HTTP(S) URL. |
| reference_scope | enum | entry for individual evidence; legacy-category for migrated entries that formerly had category-only evidence. |

## Categories

| ID | Display title | Order |
| --- | --- | --- |
| classic | Classic & everyday flavors | Curated |
| variations | Cookie & filling variations | Curated |
| seasonal-limited | Seasonal & limited editions | Alphabetical by normalized name |
| collaborations | Collaborations | Alphabetical by normalized name |
| international | International & regional flavors | Alphabetical by normalized name |

Each category has an ID, display title, description, and references (title and URL pairs). Category references are general background evidence; they are not a claim that every entry is independently verified. The migration preserved all original category and individual links. Existing entries without individual citations are explicitly marked legacy-category rather than receiving falsely attributed links. New entries must use entry with at least one credible individual source; improve older coverage when you can.

## Exports

[flavors.md](../flavors.md) is the generated unchecked upstream checklist, and [data/flavors.csv](../data/flavors.csv) is a generated UTF-8 comma-separated dataset. The CSV uses one row per flavor with the same fields, plus category_references. Reference arrays are JSON-encoded strings in CSV cells to preserve titles and URLs losslessly. Empty optional CSV cells correspond to JSON null; explicit unknown status remains unknown. Download the raw files from GitHub.

Regenerate from a clean contribution branch with:

```bash
python3 -m pip install -r requirements-dev.txt
python3 scripts/generate_catalog.py
python3 scripts/generate_catalog.py --check
```

Personal checkmarks and tasting notes do not belong in the canonical catalog. The generator refuses to overwrite checked Markdown entries. See [CONTRIBUTING.md](../CONTRIBUTING.md) for how to add a flavor.

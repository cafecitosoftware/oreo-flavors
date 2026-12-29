# Contributing to Oreo Flavor Tasting

Everyone is welcome to help improve the catalog. You do not need programming experience, a personal fork, or a tasting review to suggest a flavor.

## Choose how to contribute

| I want to… | What to do |
| --- | --- |
| Suggest a missing flavor | [Open a new flavor issue](https://github.com/cafecitosoftware/oreo-flavors/issues/new?template=new-flavor.yml). |
| Correct a name, date, region, or source | [Open a catalog correction issue](https://github.com/cafecitosoftware/oreo-flavors/issues/new?template=catalog-correction.yml). |
| Share a discovery, tasting review, collection, or early idea | Join [GitHub Discussions](https://github.com/cafecitosoftware/oreo-flavors/discussions); see the [discussion guide](DISCUSSIONS.md). |
| Suggest a project improvement | [Open a project suggestion](https://github.com/cafecitosoftware/oreo-flavors/issues/new?template=project-suggestion.yml). |
| Add or fix an entry myself | Open a pull request against the upstream repository's `main` branch. |
| Track what I have tasted | [Fork the repository](https://github.com/cafecitosoftware/oreo-flavors/fork) and update your own checklist. |

Before submitting, search [flavors.md](flavors.md), [data/flavors.json](data/flavors.json) and existing issues and pull requests for duplicates. If you find an open discussion about the same product, add your evidence there first. When evidence supports a catalog change, submit or update a relevant issue or pull request and link the discussion.

## What belongs in the catalog?

- Officially released Oreo sandwich-cookie flavors, including regional, seasonal, limited-edition, discontinued, and collaboration releases.
- Meaningfully different recipes, fillings, wafers, and selected cookie formats (for example, Double Stuf, Thins, and Gluten Free).
- Regional variants when there is evidence of a distinct product or recipe.

Do not add rumors, homemade recipes, ordinary packaging-size changes, artwork-only editions, or identical rereleases. Do not treat an old listing as proof that a flavor is currently available.

## Evidence

Provide at least one credible source for each proposed addition or factual correction. Prefer a manufacturer product page or official announcement. Established retailers, credible reporting, or original packaging photos are also useful.

Include the product name, market/country, release year if known, and a brief explanation of what the source establishes. Leave uncertain information unknown; do not invent a year or claim a release is current without evidence. Do not upload private information or images you do not have permission to share.

## Dataset redistribution

The canonical factual catalog may be included in [versioned Kaggle releases](https://www.kaggle.com/datasets/bertcafecito/oreo-flavors) under the project's existing MIT terms where authorized. Contribute only material you have the right to share under those terms; preserve source titles and links, summarize facts rather than copying protected descriptions, and exclude private tasting records and third-party images. See the [dataset license note](LICENSE-DATA.md) and [Kaggle publishing guide](docs/kaggle.md).

## Submit a pull request

1. Fork this repository.
2. Create a clean contribution branch based on the latest upstream `main`. Keep personal tasting commits on a separate branch.
3. Edit [data/flavors.json](data/flavors.json) in the `flavors` array. Match the [data dictionary](docs/data-dictionary.md) and choose the appropriate category. New entries must have at least one individual, credible source.
4. Run the generator and checks below. Commit the updated JSON, Markdown, and CSV together. Never edit generated outputs to make an upstream catalog change.
5. Keep personal tasting checkmarks and ratings in your own fork, never in a contribution.
6. Open a PR targeting `cafecitosoftware/oreo-flavors:main`; complete the pull request template and link any related issue with `Closes #123` (replace 123 with the actual issue number).
7. Respond to maintainer feedback. Keep changes focused; one flavor or one correction per PR is preferred when practical.

### Example: adding a flavor

This example is the catalog entry for Mini Chocolate Creme. To add a different flavor, copy the structure, pick a unique ID and provide the appropriate evidence. Do not duplicate this existing entry.

```json
{
  "id": "oreo-mini-chocolate-creme-us",
  "name": "Mini Chocolate Creme",
  "category": "variations",
  "country": "US",
  "market": "United States",
  "release_year": null,
  "status": "unknown",
  "cookie": "Mini chocolate wafers",
  "filling": "Chocolate creme",
  "collaboration": null,
  "references": [
    {
      "title": "OREO official product listing",
      "url": "https://www.oreo.com/products/minis-chocolate-creme-chocolate-sandwich-cookies"
    }
  ],
  "reference_scope": "entry"
}
```

Assign the ID once (suggested format: `oreo-<name-slug>-<country-code>`). Never change an existing ID when correcting a name, category, market, or release year. Use `null` for unknown optional details and `"unknown"` for unverified availability. The generator orders alphabetical categories automatically; preserve curated order for classics and variations.

### Git users

If you cloned your fork, first add the upstream remote (if it is not already configured):

```bash
git remote add upstream https://github.com/cafecitosoftware/oreo-flavors.git
git fetch upstream
git switch -c add-oreo-flavor upstream/main
```

After editing and committing your changes, push your branch to your fork and open a pull request.

## Automated validation

The Catalog validation GitHub Actions workflow runs for pull requests targeting upstream main and pushes to main. It validates the JSON schema, unique immutable IDs, duplicate flavor/market pairs, references, category ordering, Markdown conventions, and exact deterministic CSV/Markdown outputs. On PRs with a canonical base catalog it also checks prior IDs and requires individual references on new entries.

Run the same checks from the repository root using Python 3.10 or later:

```bash
python3 -m pip install -r requirements-dev.txt
python3 scripts/generate_catalog.py
python3 -m unittest discover -s tests -v
python3 scripts/generate_catalog.py --check
python3 scripts/sort_catalog.py --check
python3 scripts/validate_catalog.py
```

If a generated file is stale, run the generator again and commit all catalog changes together. The Markdown-only sorter is retained for compatibility with personal forks; upstream changes must go through the canonical generator. The generator refuses to overwrite checked tasting entries, so use a clean contribution branch and never discard your personal tasting commits.

Maintainers may also run **Actions → Sort checklist → Run workflow** from the `main` workflow version, targeting a repository-owned `catalog/` branch, e.g. `catalog/add-mini-chocolate-creme`. The workflow uses trusted main-branch code to validate and regenerate only the JSON, CSV, and Markdown, never writes to main or contributor forks, and refuses personal checkmarks. Review the PR checks before merging.

The weekly and manually triggered source-link audit reports inaccessible external URLs as warnings rather than blocking contributions on temporary outages. A maintainer still verifies whether evidence actually supports the claim. The original category-level references for migrated entries remain labeled separately; new flavors require individual sources.

## Maintainer review

Maintainers should check that:

- The product fits the catalog scope and is not a duplicate.
- The supporting evidence confirms the proposed information.
- The name, category, region, release details, and status are accurate or appropriately qualified; stable IDs are unchanged.
- New entries are unchecked, links work, and personal tasting changes are excluded.
- The PR is focused and the catalog remains readable.

Maintainers may request clarification, suggest edits, merge accepted changes, or close out-of-scope proposals with an explanation. Suggestions are reviewed as time permits; acceptance or a response date is not guaranteed.

## Community standards

Be respectful, welcoming, and constructive. Follow our [Code of Conduct](CODE_OF_CONDUCT.md). Thanks for helping other collectors discover Oreo varieties!

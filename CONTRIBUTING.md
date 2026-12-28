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

Before submitting, search [flavors.md](flavors.md) and existing issues and pull requests for duplicates. If you find an open discussion about the same product, add your evidence there first. When evidence supports a catalog change, submit or update a relevant issue or pull request and link the discussion.

## What belongs in the catalog?

- Officially released Oreo sandwich-cookie flavors, including regional, seasonal, limited-edition, discontinued, and collaboration releases.
- Meaningfully different recipes, fillings, wafers, and selected cookie formats (for example, Double Stuf, Thins, and Gluten Free).
- Regional variants when there is evidence of a distinct product or recipe.

Do not add rumors, homemade recipes, ordinary packaging-size changes, artwork-only editions, or identical rereleases. Do not treat an old listing as proof that a flavor is currently available.

## Evidence

Provide at least one credible source for each proposed addition or factual correction. Prefer a manufacturer product page or official announcement. Established retailers, credible reporting, or original packaging photos are also useful.

Include the product name, market/country, release year if known, and a brief explanation of what the source establishes. Leave uncertain information unknown; do not invent a year or claim a release is current without evidence. Do not upload private information or images you do not have permission to share.

## Submit a pull request

1. Fork this repository.
2. Create a clean contribution branch based on the latest upstream `main`. Keep personal tasting commits on a separate branch.
3. Edit [flavors.md](flavors.md), adding or correcting the entry in the appropriate category. Use this format:

   ```markdown
   - [ ] Flavor Name — Country/Region — Year
   ```

   Omit country for U.S. releases and omit the year if unknown. Add a supporting source link to the relevant section, or use an indented continuation below the entry (e.g. `  Source: [Product page](https://example.com/oreo)`).
4. Keep all master-list boxes unchecked. Do not change `tasting-notes.md` for personal ratings, or submit checked boxes from your fork.
5. Open a PR targeting `cafecitosoftware/oreo-flavors:main`; complete the pull request template and link any related issue with `Closes #123` (replace 123 with the actual issue number).
6. Respond to maintainer feedback. Keep changes focused; one flavor or one correction per PR is preferred when practical.

### Git users

If you cloned your fork, first add the upstream remote (if it is not already configured):

```bash
git remote add upstream https://github.com/cafecitosoftware/oreo-flavors.git
git fetch upstream
git switch -c add-oreo-flavor upstream/main
```

After editing and committing your changes, push your branch to your fork and open a pull request.

## Automated validation

The Catalog validation GitHub Actions workflow runs for pull requests targeting upstream main and pushes to main. It checks unchecked task-list syntax, duplicate flavor/region pairs (ignoring case and release year), metadata formatting, category sources, repository-local links, URL syntax, and alphabetical order in the seasonal, collaboration, and international categories. Classic and variation categories retain their curated order.

Run the same checks locally from the repository root using Python 3.10 or later (no dependencies):

```bash
python3 -m unittest discover -s tests -v
python3 scripts/sort_catalog.py --check
python3 scripts/validate_catalog.py
```

If the formatting check fails, run:

```bash
python3 scripts/sort_catalog.py
```

Commit the resulting changes to your contribution branch. This sorts the three alphabetical categories by case-insensitive flavor name, moves indented source notes with their entries, and preserves checked boxes in personal forks. It also moves legacy inline `· [source](URL)` links onto indented continuation lines so release-year metadata stays clean.

Maintainers can also open **Actions → Sort checklist → Run workflow**, select `main` as the workflow version, and enter a repository-owned branch such as `catalog/add-frosted-sprinkle`. The workflow formats and validates the checklist using the trusted main-branch scripts, then commits only `flavors.md` to that branch if needed. It cannot target main or contributor forks. GitHub may require approval before validation runs after a bot-generated commit; review the PR checks before merging.

A weekly and manually triggered source-link audit reports inaccessible external URLs as warnings, rather than blocking contributions because of temporary outages. A maintainer still checks whether a source supports the specific flavor claim. Private tasting checkboxes on personal forks are not subject to the upstream workflow.

## Maintainer review

Maintainers should check that:

- The product fits the catalog scope and is not a duplicate.
- The supporting evidence confirms the proposed information.
- The name, category, region, and release details are accurate or appropriately qualified.
- New entries are unchecked, links work, and personal tasting changes are excluded.
- The PR is focused and the catalog remains readable.

Maintainers may request clarification, suggest edits, merge accepted changes, or close out-of-scope proposals with an explanation. Suggestions are reviewed as time permits; acceptance or a response date is not guaranteed.

## Community standards

Be respectful, welcoming, and constructive. Follow our [Code of Conduct](CODE_OF_CONDUCT.md). Thanks for helping other collectors discover Oreo varieties!

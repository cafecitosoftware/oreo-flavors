# Oreo Flavor Tasting website

The collector tracker is a small Hugo static site. It reads [data/flavors.json](../data/flavors.json) directly through a Hugo data mount; there is no secondary catalog, server, login, or database. Its styles and browser JavaScript live under `site/static/`, the home template is `site/layouts/home.html`, and configuration is in `hugo.toml` at the repository root. The existing cartoon social-preview artwork is mounted as a static asset.

## Local development

Install [Hugo](https://gohugo.io/installation/) version 0.147.9 (standard edition is sufficient). From the root:

```bash
hugo server
```

Open the local URL shown in the terminal. For a production build and smoke test:

```bash
hugo --minify --panicOnWarning
python3 scripts/validate_site.py
node --check site/static/js/tracker.js
```

The workflow also checks real Chromium behavior at desktop and mobile widths, including filters, local storage, resets and no-JavaScript catalog access. To run that test locally, install `playwright==1.62.0` using pip, run `python3 -m playwright install chromium --only-shell`, then run `python3 scripts/smoke_test_tracker.py` after building.

The generated `public/` directory is ignored by Git. Do not commit built HTML. Adding a catalog entry updates the site automatically on the next build.

## GitHub Pages setup (one time)

A repository administrator needs to enable Pages:

1. Open [Settings → Pages](https://github.com/cafecitosoftware/oreo-flavors/settings/pages).
2. Under **Build and deployment**, select **GitHub Actions** as the source.
3. Merge the site PR, then run **Actions → Hugo tracker → Run workflow** on `main` if the first deployment did not run automatically.
4. Open the URL reported by the deployment job. The default project URL is `https://cafecitosoftware.github.io/oreo-flavors/`.

The workflow builds and validates every PR without publishing it; only pushes to main or manual main runs deploy when Pages is enabled. It reads the configured Pages base URL to support a project subpath or future custom domain. If Pages is not enabled, build verification still runs and deployment is skipped.

Optionally configure `oreo-flavors.cafecitosoftware.com` in Pages settings after confirming DNS and domain ownership; add a CNAME record pointing to `cafecitosoftware.github.io` and enable HTTPS after GitHub verifies it. No custom domain or DNS record is assumed to exist.

## Tasting behavior and privacy

- Checkboxes are stored locally in the browser using stable flavor IDs, not sent to GitHub or a backend.
- The tracker counts only the currently published catalog, and retains previously stored IDs if the catalog changes.
- Case-insensitive search, collection, country, release year, documented availability, and tasting status filters combine in the browser. Country/year options come from the canonical catalog; a non-country market or unknown country remains explicitly unknown.
- Group by **Release history** to browse documented release and rerelease years newest first, followed by unknown years. Grouping moves existing rows (no duplicate checkboxes or progress records). **Clear filters** restores the collection view and all results without changing tasting progress.
- Availability is independent of release year: `available` and `discontinued` reflect documented status only, while `unknown` means not verified. Neither a historical release nor a product listing alone confirms current availability.
- External HTTP(S) links (evidence, repository, contribution, community, Kaggle and future Markdown links) open in a new tab/window using native HTML links with `target="_blank"` and `rel="noopener noreferrer"`. An arrow and screen-reader text indicate the new tab. Relative links, fragments, same-origin URLs and non-web links keep normal navigation. Hugo templates and Markdown use the shared `site-link.html` partial; no JavaScript is needed.
- Tasting-status changes preserve nearby list position and keyboard focus when a flavor disappears from a filtered view. Reset progress requires confirmation.
- Use **Add tasting notes** / **Edit tasting notes** for any flavor to save an optional thumbs-up/thumbs-down rating, tasting date, review up to 1,000 characters, and would-buy-again preference. Filter for entries, would-buy-again favorites, or thumbs-up/thumbs-down ratings. Notes are stored separately from checkmarks by stable flavor ID; saving or deleting a note does not change a checkmark, and resetting checkmarks does not delete journal entries. Delete an entry explicitly in its editor.
- If local storage is unavailable, a notice explains that progress and notes are session-only.
- The entire catalog remains readable with JavaScript disabled.
- **Export progress** downloads a local JSON backup containing a format identifier, version, checked stable IDs, and private journal entries. Version 2 backups include journal records; legacy version 1 checkmark-only backups remain supported. **Import progress** merges the backup without removing checkmarks or overwriting existing journal entries; conflicting entries are skipped and reported. Invalid or oversized (over 1 MB) files are rejected. IDs not in the current catalog are kept but do not count toward completion until they appear in a future release.
- **Theme** defaults to your operating system preference and responds to changes automatically. Choose Light or Dark explicitly using the header selector; the choice is saved locally when storage is available. Without JavaScript, the system theme still works.
- **Print full checklist** opens the browser print dialog (including Save as PDF). The printer-friendly version always contains the full catalog in collection order, with your current checkmarks and count, black ink on white, and no navigation, filters, artwork, links to evidence, or private journal entries. Browser printing also works without JavaScript, with blank checkboxes. Screen filters and grouping are unchanged.
- **Collector achievements** is an optional expandable section with five tasting milestones (5, 15, 25, 50, 100) and Global Collector (five distinct country codes from checked, individually sourced catalog releases). A checkmark is a self-reported taste, not proof of travel or purchase; unknown or legacy-category-only markets do not count. Achievements recalculate from the current catalog and local checkmarks on imports, resets and catalog growth. An unlocked badge can be previewed and copied as GitHub Markdown with a local clipboard/manual copy fallback. Static badge artwork and link contain only the selected milestone; no private journal, location, flavor IDs or exact count is exposed.
- **Share my progress** opens an explicit preview with the tasted count, current catalog total, rounded completion percentage, and canonical tracker URL. Use native text sharing where supported, copy the text (manual selection fallback if clipboard permission is blocked), or download a 1200×630 PNG progress card generated locally from the same aggregate counts and the site's existing cartoon art. Neither the share text nor PNG contains journal entries, flavor IDs, ratings, dates or other private data. The page never shares automatically; your device's selected share target controls delivery.
- Backups are read and written locally; no upload, account or network transfer is involved. Keep backups private because they may include personal reviews and tasting dates. Never submit a personal backup to GitHub or Kaggle.
- Personal Markdown checkmarks in GitHub forks remain a separate workflow. Website progress is tied to this browser and site origin and does not automatically synchronize across devices or a future domain change; export before switching domains, then import on the new site.

Follow [CONTRIBUTING.md](../CONTRIBUTING.md) to submit a new flavor or correct evidence. The site is independent and fan-maintained.

<h1 align="center">🍪 Oreo Flavor Tasting</h1>

<p align="center">
  <strong>Discover new flavors. Check off your favorites. Share your discoveries.</strong>
</p>

<p align="center">
  A community-maintained Oreo flavor list and tasting checklist for curious cookie collectors around the world.
</p>

<p align="center">
  <a href="flavors.md"><img alt="Explore the checklist" src="https://img.shields.io/badge/EXPLORE-CHECKLIST-006BB6?style=for-the-badge&amp;logo=markdown&amp;logoColor=white"></a>
  <a href="https://github.com/cafecitosoftware/oreo-flavors/fork"><img alt="Fork on GitHub" src="https://img.shields.io/badge/START-YOUR%20FORK-49352B?style=for-the-badge&amp;logo=github&amp;logoColor=white"></a>
  <a href="https://github.com/cafecitosoftware/oreo-flavors/issues/new?template=new-flavor.yml"><img alt="Suggest a new flavor" src="https://img.shields.io/badge/SUGGEST-A%20FLAVOR-198754?style=for-the-badge"></a>
</p>

<p align="center">
  <a href="https://github.com/cafecitosoftware/oreo-flavors/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/cafecitosoftware/oreo-flavors?style=flat-square&amp;color=E4A11B"></a>
  <a href="https://github.com/cafecitosoftware/oreo-flavors/forks"><img alt="GitHub forks" src="https://img.shields.io/github/forks/cafecitosoftware/oreo-flavors?style=flat-square&amp;color=006BB6"></a>
  <a href="https://github.com/cafecitosoftware/oreo-flavors/issues"><img alt="Open issues" src="https://img.shields.io/github/issues/cafecitosoftware/oreo-flavors?style=flat-square&amp;color=198754"></a>
  <a href="https://github.com/cafecitosoftware/oreo-flavors/commits/main"><img alt="Latest commit" src="https://img.shields.io/github/last-commit/cafecitosoftware/oreo-flavors?style=flat-square&amp;color=6B46C1"></a>
  <a href="https://github.com/cafecitosoftware/oreo-flavors/blob/main/LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-49352B?style=flat-square"></a>
</p>

---

## 🍪 The checklist

From the original cookie to limited-edition Oreos and unusual international flavors, this project lets you build a personal record of what you have tried. It's a growing, source-supported catalog of sandwich cookies and selected product variations.

| Collection | A taste of what's inside |
| :--- | :--- |
| [🍫 Classic & everyday flavors](flavors.md#classic--everyday-flavors) | Original, Golden, Birthday Cake |
| [🥛 Cookie & filling variations](flavors.md#cookie--filling-variations) | Double Stuf, Mega Stuf, Thins |
| [🎃 Seasonal & limited editions](flavors.md#seasonal--limited-editions) | Banana Pudding, Blackout Cake, Apple Pie à la Mode |
| [🤝 Collaborations](flavors.md#collaborations) | Reese's, Coca-Cola, Post Malone |
| [🌎 International & regional flavors](flavors.md#international--regional-flavors) | Hot Chicken Wing and Wasabi from China |

**[Browse the full checklist →](flavors.md)**

The catalog is not exhaustive or a guarantee of current store availability. The master list intentionally starts with all boxes unchecked.

## 📊 Download the catalog

The [canonical JSON catalog](data/flavors.json) is the single source of truth. The Markdown checklist and CSV are generated from it for collectors and developers.

| Format | Use |
| :--- | :--- |
| [Markdown checklist](flavors.md) | Track your tastings in a GitHub fork |
| [JSON catalog](data/flavors.json) | Build apps, filters, and integrations |
| [CSV dataset](data/flavors.csv) | Open in spreadsheets or import into analytics tools |

Download a file using its GitHub **Raw** or download button. See the [data dictionary](docs/data-dictionary.md) and [JSON schema](data/flavors.schema.json) for stable IDs, documented release years, unknown values, and source attribution. The public catalog never includes personal tasting progress.

## 📦 Kaggle dataset distribution

**[Download the dataset on Kaggle](https://www.kaggle.com/datasets/bertcafecito/oreo-flavors)**. The [Kaggle publishing guide](docs/kaggle.md) documents the versioned CSV/JSON package, source attribution, existing MIT terms and release workflow. GitHub remains the canonical catalog; private tasting records and images are not distributed.

## 🌐 Web tasting tracker

A mobile-friendly Hugo tracker is included in this repository. Browse and search the catalog by collection, country, documented release year, availability or tasting status; switch to release history to explore newest documented releases first; check off flavors and track your personal progress in your browser without a GitHub account. When GitHub Pages is enabled, the site is published at [the tracker URL](https://cafecitosoftware.github.io/oreo-flavors/).

Release history includes rereleases and clearly marks unknown years. Availability is separate from release history; an unverified listing does not establish current stock.

Keep a private tasting journal for each flavor: give it a thumbs up or thumbs down, record a tasting date, write notes, and mark whether you would buy it again. Filter your collection by journal entries, favorites, thumbs-up ratings, or thumbs-down ratings. Notes stay in your browser, separate from checkmarks and the public dataset.

External evidence, GitHub, and Kaggle links open in a separate browser tab so your tasting checklist, filters and browsing position stay intact. Internal navigation stays in the current tab.

Choose **System**, **Light**, or **Dark** in the header to personalize the tracker, and use **Print full checklist** for an ink-friendly, categorized paper checklist or PDF with your current checkmarks. Printing includes the full catalog regardless of filters and excludes private tasting notes.

Open **Collector achievements** to unlock Cookie Rookie (5), Explorer (15), Collector (25), Master (50), Legend (100), and Global Collector (5 individually sourced catalog markets). Achievements are calculated from your local checkmarks; optionally copy an unlocked badge as GitHub Markdown. No journal entries or location data are shared.

Use **Share my progress** to preview and share your aggregate tasted count, percentage and tracker link, copy text, or download a cartoon-style PNG card. Your notes, ratings and individual checkmarks are never included in the shared result.

See the [website development and deployment guide](docs/site.md) for local builds and Pages setup. The website uses the canonical catalog directly; progress stays in your browser. Use **Export progress** to download a private JSON backup of checkmarks and journal entries and **Import progress** to merge it on another browser or device without overwriting existing entries. Version 1 checkmark-only backups still import. No account or upload is required.

## ✅ Start your personal tasting collection

Start your own Oreo tasting challenge by tracking the flavors you have tried. You only need a GitHub account — no app, installation, database, or subscription.

1. **[Fork this repository](https://github.com/cafecitosoftware/oreo-flavors/fork)** to create your own copy.
2. Open `flavors.md` in your fork and select the pencil icon to edit it.
3. Change `- [ ]` to `- [x]` next to each flavor you've tried.
4. Select **Commit changes** to save your progress.
5. Optionally, add ratings, dates, and notes to `tasting-notes.md`.

For example, your personal checklist might look like this:

- [x] Original
- [x] Golden
- [ ] Birthday Cake
- [ ] Dark Chocolate

<details>
<summary>See the Markdown you can edit in your fork</summary>

```markdown
- [x] Original
- [x] Golden
- [ ] Birthday Cake
- [ ] Dark Chocolate
```

</details>

These are sample checkmarks only; the [master checklist](flavors.md) remains unchecked.

> **Keep a journal:** Use [tasting-notes.md](tasting-notes.md) to record when you tried each cookie, give it a rating, and remember which ones you'd buy again. Public forks and their commit history are visible to others, so avoid sharing private information.

### Keep your fork fresh

When the community adds new releases, open your fork and choose **Sync fork → Update branch**. If GitHub reports a conflict, keep your existing checkmarks and add the new entries unchecked. Never discard your personal commits just to synchronize. You can also copy new entries manually from the upstream checklist. Do not run the catalog generator on a fork with personal checkmarks; use a clean contribution branch.

## 💬 Join the collector community

Visit [GitHub Discussions](https://github.com/cafecitosoftware/oreo-flavors/discussions) to share flavor discoveries, tasting reviews, collection showcases, and ideas with other Oreo fans. New collectors are welcome!

Use discussions for conversations and early ideas; use the [issue templates](https://github.com/cafecitosoftware/oreo-flavors/issues/new/choose) when you have a concrete catalog addition, correction, or project proposal. Read our [discussion guide](DISCUSSIONS.md) and [Code of Conduct](CODE_OF_CONDUCT.md) before posting.

## 🌍 Help build the collection

Found an Oreo we missed? Anyone can contribute — even without programming experience.

| I want to… | Get started |
| :--- | :--- |
| 🍪 Submit a missing flavor | [Suggest a new Oreo flavor](https://github.com/cafecitosoftware/oreo-flavors/issues/new?template=new-flavor.yml) |
| 🔎 Fix an incorrect entry | [Submit a catalog correction](https://github.com/cafecitosoftware/oreo-flavors/issues/new?template=catalog-correction.yml) |
| 💡 Share an idea | [Suggest a project improvement](https://github.com/cafecitosoftware/oreo-flavors/issues/new?template=project-suggestion.yml) |
| 🛠️ Make a change myself | [Read the contribution guidelines](CONTRIBUTING.md) |

Please search for duplicates and provide a credible source, such as a product page, announcement, retailer listing, article, or original packaging photo. Keep your personal tasting notes and checkmarks in your fork rather than sending them to the master list.

Read our [community code of conduct](CODE_OF_CONDUCT.md) before contributing.

### Add a new flavor

No programming required: use the **[new flavor issue form](https://github.com/cafecitosoftware/oreo-flavors/issues/new?template=new-flavor.yml)** with the name, market, and a credible source.

For a pull request, edit [data/flavors.json](data/flavors.json) rather than the generated Markdown. Run:

```bash
python3 -m pip install -r requirements-dev.txt
python3 scripts/generate_catalog.py
python3 scripts/generate_catalog.py --check
```

See the [step-by-step contribution guide](CONTRIBUTING.md#submit-a-pull-request) for an example flavor record, testing commands, and evidence requirements.

## ⭐ Star this repository

If you enjoy the checklist, click the **Star** button at the top of the [repository](https://github.com/cafecitosoftware/oreo-flavors).

- **Make the project easier to discover:** Stars signal community interest and can help other Oreo fans find the repository.
- **Bookmark the checklist:** Your starred repositories make it easy to return when you find a new flavor.
- **Support community contributions:** A star shows that people value the project and encourages maintainers and contributors to keep improving it.

There is no cost and no commitment. A star is a simple way to support the project — sharing a fork or submitting a flavor is welcome, too!

[![GitHub stars](https://img.shields.io/github/stars/cafecitosoftware/oreo-flavors?style=for-the-badge&color=E4A11B)](https://github.com/cafecitosoftware/oreo-flavors/stargazers)

## 📂 What's in the repository?

| File | Purpose |
| :--- | :--- |
| [data/flavors.json](data/flavors.json) | Canonical machine-readable catalog |
| [data/flavors.schema.json](data/flavors.schema.json) | JSON schema |
| [data/flavors.csv](data/flavors.csv) | Generated CSV export |
| [flavors.md](flavors.md) | Generated master flavor checklist |
| [docs/data-dictionary.md](docs/data-dictionary.md) | Field definitions and evidence rules |
| [docs/site.md](docs/site.md) | Hugo website development and deployment |
| [tasting-notes.md](tasting-notes.md) | Optional personal tasting journal |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to suggest or add varieties |
| [DISCUSSIONS.md](DISCUSSIONS.md) | Collector community, conversation, and moderation guide |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Community behavior and moderation |
| [LICENSE](LICENSE) | MIT license |

## License & disclaimer

This project is available under the [MIT License](LICENSE).

OREO is a trademark of Mondelēz International. This independent, fan-maintained project is not affiliated with or endorsed by Mondelēz International. Availability varies by country and time.

---

<p align="center">
  🍪 <strong>Happy collecting!</strong> · Maintained by <a href="https://github.com/cafecitosoftware">Cafecito Software</a> and the community.
</p>

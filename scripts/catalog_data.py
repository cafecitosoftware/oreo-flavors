"""Canonical catalog loading, validation, ordering and deterministic exports."""
import csv
import io
import json
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker

if __package__:
    from .validate_catalog import normalized
else:
    from validate_catalog import normalized

ROOT = Path(__file__).resolve().parents[1]
CATEGORY_IDS = ("classic", "variations", "seasonal-limited", "collaborations", "international")
CATEGORY_TITLES = ("Classic & everyday flavors", "Cookie & filling variations",
                   "Seasonal & limited editions", "Collaborations", "International & regional flavors")
ORDERED = frozenset(CATEGORY_IDS[2:])
FIELDS = ("id", "name", "category", "country", "market", "release_year", "status",
          "cookie", "filling", "collaboration", "reference_scope", "references", "category_references")


def read_json(path):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def ordered_flavors(data):
    result = []
    for category in CATEGORY_IDS:
        entries = [f for f in data["flavors"] if f["category"] == category]
        if category in ORDERED:
            entries.sort(key=lambda f: (normalized(f["name"]), normalized(f["market"] or ""), f["id"]))
        result.extend(entries)
    return result


def valid_reference(ref):
    try:
        url = urlsplit(ref["url"])
        return url.scheme in {"http", "https"} and bool(url.hostname) and not url.username and not url.password
    except ValueError:
        return False


def validate(data, schema, *, check_order=True, baseline=None):
    errors = []
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for error in sorted(validator.iter_errors(data), key=lambda e: str(list(e.absolute_path))):
        path = ".".join(str(p) for p in error.absolute_path) or "catalog"
        errors.append(f"{path}: {error.message}")
    if errors:
        return errors
    if tuple(c["id"] for c in data["categories"]) != CATEGORY_IDS:
        errors.append("Categories must appear exactly once in the canonical order.")
    if tuple(c["title"] for c in data["categories"]) != CATEGORY_TITLES:
        errors.append("Category display titles must preserve the checklist headings.")
    seen_ids, seen_keys = set(), set()
    used_categories = set()
    for category in data["categories"]:
        if "\n" in category["description"] or "\r" in category["description"]:
            errors.append(f"{category['id']}: category descriptions must be single-line.")
        for ref in category["references"]:
            if not valid_reference(ref):
                errors.append(f"{category['id']}: invalid public source URL {ref['url']}")
    old = {f["id"]: f for f in baseline["flavors"]} if baseline else {}
    old_keys = {flavor_key(f): f["id"] for f in old.values()}
    for f in data["flavors"]:
        ident = f["id"]
        if ident in seen_ids:
            errors.append(f"{ident}: duplicate stable ID.")
        seen_ids.add(ident)
        key = flavor_key(f)
        if key in seen_keys:
            errors.append(f"{ident}: duplicate flavor/market.")
        seen_keys.add(key)
        used_categories.add(f["category"])
        if "—" in f["name"] or (f["market"] and "—" in f["market"]):
            errors.append(f"{ident}: name/market cannot contain the Markdown metadata delimiter.")
        if f["country"] == "US" and normalized(f["market"] or "") != "united states":
            errors.append(f"{ident}: use United States as the US market name.")
        if f["country"] != "US" and normalized(f["market"] or "") == "united states":
            errors.append(f"{ident}: United States market requires US country code.")
        for ref in f["references"]:
            if not valid_reference(ref):
                errors.append(f"{ident}: invalid public source URL {ref['url']}")
        if baseline is not None:
            if key in old_keys and old_keys[key] != ident:
                errors.append(f"{ident}: preserve existing stable ID {old_keys[key]}.")
            if f["reference_scope"] == "legacy-category" and (
                ident not in old or old[ident]["reference_scope"] != "legacy-category"
            ):
                errors.append(f"{ident}: new or previously entry-sourced records need individual references.")
    if used_categories != set(CATEGORY_IDS):
        errors.append("Every category must contain at least one flavor.")
    if check_order and data["flavors"] != ordered_flavors(data):
        errors.append("Flavor order is not canonical; run python3 scripts/generate_catalog.py.")
    return errors


def flavor_key(f):
    # Same product in the same country is a duplicate; when country is unknown,
    # distinguish the documented region rather than assuming a US release.
    return (normalized(f["name"]), f["country"] or normalized(f["market"] or ""))


def format_ref(ref):
    return f"[{ref['title']}]({ref['url']})"


def render_markdown(data):
    lines = [
        "# 🍪 Oreo Flavor Checklist", "",
        "<!-- Generated from data/flavors.json. Edit the JSON for upstream contributions. -->", "",
        "Check off each variety you have tasted in your own fork. All boxes are deliberately unchecked in the upstream repository.", "",
        "Edit this Markdown file, change `- [ ]` to `- [x]` beside a flavor, and commit your changes. You can keep optional dates, ratings and notes in [tasting-notes.md](tasting-notes.md).", "",
        "This is a growing catalog of sandwich cookies and selected cookie variations, not a complete worldwide release history or a shopping/availability guide. Unless otherwise noted, entries refer to U.S. releases; years indicate a documented release, not necessarily the first or only release.", "",
    ]
    for category in data["categories"]:
        refs = category["references"]
        source_text = ("Source: " if len(refs) == 1 else "Sources: ") + ", ".join(map(format_ref, refs)) + "."
        lines.extend([f"## {category['title']}", "", " ".join(filter(None, (category["description"], source_text))), ""])
        for flavor in data["flavors"]:
            if flavor["category"] != category["id"]:
                continue
            parts = [flavor["name"]]
            if flavor["country"] != "US":
                parts.append(flavor["market"] or "Unknown market")
            if flavor["release_year"] is not None:
                parts.append(str(flavor["release_year"]))
            lines.append("- [ ] " + " — ".join(parts))
            lines.extend("  Source: " + format_ref(ref) for ref in flavor["references"])
        lines.append("")
    lines.extend(["---", "", "Missing a flavor? Follow the [contribution guide](CONTRIBUTING.md).", ""])
    return "\n".join(lines)


def render_csv(data):
    # JSON-encoded arrays preserve reference titles, URLs and commas losslessly.
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    categories = {c["id"]: c for c in data["categories"]}
    for f in data["flavors"]:
        row = dict(f)
        row["references"] = json.dumps(f["references"], ensure_ascii=False, separators=(",", ":"))
        row["category_references"] = json.dumps(categories[f["category"]]["references"], ensure_ascii=False, separators=(",", ":"))
        writer.writerow(row)
    return buffer.getvalue()


def render_json(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"

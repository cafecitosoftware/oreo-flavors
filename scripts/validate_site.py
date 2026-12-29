"""Verify built Hugo output against the canonical catalog (standard library only)."""
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


class TrackerHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.flavor_ids = []
        self.checkbox_ids = []
        self.discovery = {}
        self.checks = []
        self.categories = []
        self.urls = []
        self.progress_max = None
        self.star_url = None
        self.canonical_url = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "li" and "data-flavor-id" in attrs:
            self.flavor_ids.append(attrs["data-flavor-id"])
            self.discovery[attrs["data-flavor-id"]] = (
                attrs.get("data-country"), attrs.get("data-year"), attrs.get("data-availability")
            )
        if tag == "input" and attrs.get("type") == "checkbox":
            self.checkbox_ids.append(attrs.get("data-id"))
            self.checks.append("checked" in attrs)
        if tag == "section" and "data-category" in attrs:
            self.categories.append(attrs["data-category"])
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical_url = attrs.get("href")
        if tag == "a" and "star-link" in attrs.get("class", "").split():
            self.star_url = attrs.get("href")
        if tag == "progress" and attrs.get("id") == "progress":
            self.progress_max = attrs.get("max")
        if tag in ("a", "link", "script", "img"):
            url = attrs.get("href") or attrs.get("src")
            if url:
                self.urls.append(url)


def main():
    data = json.loads((ROOT / "data/flavors.json").read_text(encoding="utf-8"))
    expected = [f["id"] for f in data["flavors"]]
    html = (ROOT / "public/index.html").read_text(encoding="utf-8")
    parser = TrackerHTML()
    parser.feed(html)
    assert parser.flavor_ids == expected, "Build must render all flavors in canonical order"
    assert parser.discovery == {
        f["id"]: (f["country"] or "unknown", str(f["release_year"] or "unknown"), f["status"])
        for f in data["flavors"]
    }, "Discovery metadata must match canonical country, release year and status"
    assert parser.checkbox_ids == expected, "Every flavor must have one matching stable-ID checkbox"
    assert not any(parser.checks), "Public catalog must start unchecked"
    assert parser.categories == [c["id"] for c in data["categories"]], "All collections must be rendered"
    assert parser.progress_max == str(len(expected)), "Progress total must come from the canonical catalog"
    assert "Independent, fan-maintained project" in html, "Fan-project disclaimer missing"
    for path in ("css/tracker.css", "js/tracker.js", "images/social-preview.jpg"):
        assert (ROOT / "public" / path).is_file(), f"Missing static asset: {path}"
        assert any(urlsplit(url).path.endswith("/" + path) for url in parser.urls), f"Unlinked asset: {path}"
    for suffix in ("", "/blob/main/CONTRIBUTING.md", "/issues/new?template=new-flavor.yml"):
        assert "https://github.com/cafecitosoftware/oreo-flavors" + suffix in parser.urls, f"Missing project link: {suffix}"
    assert parser.star_url == "https://github.com/cafecitosoftware/oreo-flavors", "Star action must lead to repository"
    for badge in ("cookie-rookie", "explorer", "collector", "master", "legend", "global-collector"):
        path = ROOT / "public" / "badges" / (badge + ".svg")
        assert path.is_file() and "<svg" in path.read_text(encoding="utf-8"), f"Missing achievement badge: {badge}"
    print(f"Hugo site validated: {len(expected)} flavors, stable IDs, five categories, assets, and project links.")


if __name__ == "__main__":
    main()

"""Verify built Hugo output against the canonical catalog (standard library only)."""
from html.parser import HTMLParser
import json
import shutil
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path
from urllib.parse import urljoin, urlsplit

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
        self.anchors = []
        self.active_anchor = None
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
        if tag == "a":
            self.active_anchor = {"attrs": attrs, "text": "", "icon": False, "announcement": False}
            self.anchors.append(self.active_anchor)
        if self.active_anchor is not None and tag == "span":
            classes = attrs.get("class", "").split()
            if "external-link-icon" in classes:
                self.active_anchor["icon"] = attrs.get("aria-hidden") == "true"
            if "visually-hidden" in classes:
                self.active_anchor["announcement"] = True
        if tag == "a" and "star-link" in attrs.get("class", "").split():
            self.star_url = attrs.get("href")
        if tag == "progress" and attrs.get("id") == "progress":
            self.progress_max = attrs.get("max")
        if tag in ("a", "link", "script", "img"):
            url = attrs.get("href") or attrs.get("src")
            if url:
                self.urls.append(url)


    def handle_endtag(self, tag):
        if tag == "a":
            self.active_anchor = None

    def handle_data(self, data):
        if self.active_anchor is not None:
            self.active_anchor["text"] += data


def origin(url):
    parsed = urlsplit(url)
    return (parsed.scheme.lower(), parsed.hostname, parsed.port or {"http": 80, "https": 443}.get(parsed.scheme))


def check_link_policy(parser, base):
    for anchor in parser.anchors:
        attrs = anchor["attrs"]
        href = attrs.get("href", "")
        destination = urljoin(base, href)
        external = urlsplit(destination).scheme in ("http", "https") and origin(destination) != origin(base)
        if external:
            assert attrs.get("target") == "_blank", f"External link opens in same tab: {href}"
            assert {"noopener", "noreferrer"} <= set(attrs.get("rel", "").split()), f"Unsafe external link: {href}"
            assert anchor["icon"] and anchor["announcement"] and "opens in a new tab" in anchor["text"], f"Missing announcement: {href}"
        else:
            assert attrs.get("target") != "_blank" and not anchor["icon"] and not anchor["announcement"], f"Unexpected new tab: {href}"


def validate_markdown_links():
    # Render the shared hook in a disposable Hugo site. No test-only page goes live.
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "layouts/partials").mkdir(parents=True)
        (root / "layouts/_markup").mkdir()
        (root / "content").mkdir()
        for path in ("partials/site-link.html", "_markup/render-link.html"):
            shutil.copyfile(ROOT / "site/layouts" / path, root / "layouts" / path)
        base = "https://example.test/oreo/"
        (root / "hugo.toml").write_text(f'baseURL = "{base}"\ndisableKinds = ["taxonomy", "term", "RSS", "sitemap"]\n', encoding="utf-8")
        (root / "layouts/home.html").write_text("{{ .Content }}", encoding="utf-8")
        (root / "content/_index.md").write_text("""---
title: Links
---
[External](https://other.test/page)
[HTTP](http://other.test/page)
[External protocol relative](//other.test/page)
[Same host different scheme](http://example.test/oreo/)
[Same host different port](https://example.test:8443/oreo/)
[Lookalike](https://example.test.other.test/)
[Internal absolute](https://example.test/oreo/page)
[Internal default port](https://example.test:443/oreo/page)
[Internal protocol relative](//example.test/oreo/page)
[Relative](page)
[Root relative](/oreo/page)
[Anchor](#section)
[Email](mailto:test@example.test)
[Telephone](tel:+15550100)
""", encoding="utf-8")
        subprocess.run(["hugo", "--source", str(root), "--panicOnWarning"], check=True, text=True)
        parsed = TrackerHTML()
        parsed.feed((root / "public/index.html").read_text(encoding="utf-8"))
        assert len(parsed.anchors) == 14, "Markdown fixture must render all links"
        check_link_policy(parsed, base)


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
    check_link_policy(parser, parser.canonical_url)
    validate_markdown_links()
    assert parser.star_url == "https://github.com/cafecitosoftware/oreo-flavors", "Star action must lead to repository"
    for badge in ("cookie-rookie", "explorer", "collector", "master", "legend", "global-collector"):
        path = ROOT / "public" / "badges" / (badge + ".svg")
        assert path.is_file() and "<svg" in path.read_text(encoding="utf-8"), f"Missing achievement badge: {badge}"
    print(f"Hugo site validated: {len(expected)} flavors, stable IDs, five categories, assets, and project links.")


if __name__ == "__main__":
    main()

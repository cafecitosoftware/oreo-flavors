"""Browser smoke tests against Hugo's rendered output; run after building."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from validate_site import TrackerHTML

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def smoke(browser, url, catalog, width, height):
    ctx = browser.new_context(
        viewport={"width": width, "height": height},
        is_mobile=width < 500,
        has_touch=width < 500,
    )
    try:
        page = ctx.new_page()
        errors = []
        failures = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda response: failures.append(response.url)
                if response.status >= 400 and urlsplit(response.url).hostname == "127.0.0.1"
                and not urlsplit(response.url).path.endswith("/favicon.ico") else None)
        page.goto(url)
        page.wait_for_selector("#controls:not([hidden])")
        entries = catalog["flavors"]
        assert page.locator("[data-flavor-id]").count() == len(entries)
        assert page.locator("#progress").get_attribute("max") == str(len(entries))
        assert page.locator(".hero-image").evaluate("(e) => e.complete && e.naturalWidth > 0")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"Horizontal overflow at {width}px"
        assert page.locator("#tried-count").inner_text() == "0"
        checkbox = page.locator(".taste-checkbox").first
        checkbox.check()
        assert page.locator("#tried-count").inner_text() == "1"
        page.reload()
        page.wait_for_selector("#controls:not([hidden])")
        assert checkbox.is_checked(), "Stable-ID progress should survive refresh"
        page.locator("#search").fill(entries[0]["name"])
        assert page.locator("[data-flavor-id]:visible").count() >= 1
        assert page.locator(f'[data-flavor-id="{entries[0]["id"]}"]').is_visible()
        page.locator("#search").fill("nonexistent-cookie-zzzzzz")
        assert page.locator("#empty").is_visible()
        page.locator("#reset-filters").click()
        assert page.locator("[data-flavor-id]:visible").count() == len(entries)
        category = catalog["categories"][-1]["id"]
        page.locator("#category").select_option(category)
        assert page.locator("[data-flavor-id]:visible").count() == sum(f["category"] == category for f in entries)
        page.locator("#reset-filters").click()
        page.locator("#tasting-filter").select_option("tried")
        assert page.locator("[data-flavor-id]:visible").count() == 1
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.locator("#reset-progress").click()
        assert page.locator("#tried-count").inner_text() == "1"
        page.once("dialog", lambda dialog: dialog.accept())
        page.locator("#reset-progress").click()
        assert page.locator("#tried-count").inner_text() == "0"
        assert not errors, errors
        assert not failures, failures
        print(f"{width}px: verified catalog, layout, image, filters, persisted progress and confirmed reset.")
    finally:
        ctx.close()


def main():
    catalog = json.loads((ROOT / "data/flavors.json").read_text(encoding="utf-8"))
    parser = TrackerHTML()
    parser.feed((ROOT / "public/index.html").read_text(encoding="utf-8"))
    assert parser.canonical_url, "Canonical URL missing"
    base_path = urlsplit(parser.canonical_url).path.rstrip("/") + "/"
    with TemporaryDirectory() as temp:
        # Serve at the actual build subpath, including a future custom-domain root.
        directory = ROOT / "public"
        if base_path != "/":
            subpath = Path(temp) / base_path.strip("/")
            subpath.parent.mkdir(parents=True, exist_ok=True)
            subpath.symlink_to(directory, target_is_directory=True)
            directory = Path(temp)
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(directory)))
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_port}{base_path}"
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                try:
                    for width, height in [(1440, 1000), (390, 844), (320, 720)]:
                        smoke(browser, url, catalog, width, height)
                    context = browser.new_context(java_script_enabled=False)
                    page = context.new_page()
                    page.goto(url)
                    assert page.locator("[data-flavor-id]:visible").count() == len(catalog["flavors"])
                    assert page.locator("noscript p").is_visible()
                    assert page.locator(".taste-checkbox").first.is_disabled()
                    context.close()
                    print("No JavaScript: full read-only catalog remains visible.")
                    context = browser.new_context()
                    context.add_init_script("Object.defineProperty(window, 'localStorage', {get() {throw new Error('blocked');}});")
                    page = context.new_page()
                    page.goto(url)
                    assert page.locator("#storage-notice").is_visible()
                    page.locator(".taste-checkbox").first.check()
                    assert page.locator("#tried-count").inner_text() == "1"
                    context.close()
                    print("Blocked storage: clear notice and session-only progress.")
                finally:
                    browser.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()

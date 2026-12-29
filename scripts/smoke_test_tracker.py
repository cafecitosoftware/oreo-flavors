"""Browser smoke tests against Hugo's rendered output; run after building."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import struct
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
        discovery_smoke(page, entries)
        page.locator("#tasting-filter").select_option("tried")
        assert page.locator("[data-flavor-id]:visible").count() == 1
        page.once("dialog", lambda dialog: dialog.dismiss())
        page.locator("#reset-progress").click()
        assert page.locator("#tried-count").inner_text() == "1"
        page.once("dialog", lambda dialog: dialog.accept())
        page.locator("#reset-progress").click()
        assert page.locator("#tried-count").inner_text() == "0"
        scroll_smoke(page, entries)
        journal_smoke(page, entries, width)
        assert not errors, errors
        assert not failures, failures
        print(f"{width}px: verified discovery filters, release history, stable scroll/focus, persistence and reset.")
    finally:
        ctx.close()


def visible_ids(page):
    return page.locator("[data-flavor-id]:visible").evaluate_all(
        "(rows) => rows.map(row => row.dataset.flavorId)"
    )


def discovery_smoke(page, entries):
    by_id = {f["id"]: f for f in entries}
    sample = next(f for f in entries if f["country"] and f["release_year"])
    page.locator("#search").fill(sample["name"].upper())
    assert sample["id"] in visible_ids(page)
    page.locator("#reset-filters").click()
    page.locator("#country").select_option(sample["country"])
    page.locator("#release-year").select_option(str(sample["release_year"]))
    page.locator("#category").select_option(sample["category"])
    page.locator("#availability").select_option(sample["status"])
    expected = {f["id"] for f in entries if f["country"] == sample["country"]
                and f["release_year"] == sample["release_year"]
                and f["category"] == sample["category"] and f["status"] == sample["status"]}
    assert set(visible_ids(page)) == expected
    page.locator("#reset-filters").click()
    for availability in ["available", "discontinued", "unknown"]:
        page.locator("#availability").select_option(availability)
        expected = {f["id"] for f in entries if f["status"] == availability}
        assert set(visible_ids(page)) == expected
        assert page.locator("#empty").is_visible() == (not expected)
        page.locator("#reset-filters").click()
    # Exercise both non-unknown statuses even while the real catalog has none.
    fixture = page.locator("[data-flavor-id]").first
    original = fixture.get_attribute("data-availability")
    for availability in ["available", "discontinued"]:
        fixture.evaluate("(row, state) => row.dataset.availability = state", availability)
        page.locator("#availability").select_option(availability)
        assert fixture.is_visible()
        page.locator("#reset-filters").click()
    fixture.evaluate("(row, state) => row.dataset.availability = state", original)

    page.locator("#catalog-view").select_option("year")
    years = page.locator("[data-history-year]:visible").evaluate_all(
        "(groups) => groups.map(group => group.dataset.historyYear)"
    )
    expected_years = sorted({str(f["release_year"]) for f in entries if f["release_year"]}, key=int, reverse=True)
    if any(f["release_year"] is None for f in entries):
        expected_years.append("unknown")
    assert years == expected_years
    ids = visible_ids(page)
    assert len(ids) == len(entries) and len(set(ids)) == len(entries)
    for year in years:
        group = page.locator(f'[data-history-year="{year}"]')
        actual = group.locator("[data-flavor-id]").evaluate_all("(rows) => rows.map(row => row.dataset.flavorId)")
        assert all(str(by_id[id]["release_year"] or "unknown") == year for id in actual)
    if "unknown" in years:
        page.locator("#release-year").select_option("unknown")
        assert all(by_id[id]["release_year"] is None for id in visible_ids(page))
    page.locator("#reset-filters").click()
    assert page.locator("#catalog-view").input_value() == "collection"
    assert visible_ids(page) == [f["id"] for f in entries]
    assert page.locator("#tried-count").inner_text() == "1"


def scroll_smoke(page, entries):
    # Save nearby row position and verify keyboard focus stays in the list
    # when an item is removed from either tasting filter.
    page.locator("#reset-filters").click()
    page.locator("#catalog-view").select_option("year")
    page.locator("#tasting-filter").select_option("untried")
    in_view = page.locator("[data-flavor-id]:visible")
    target = in_view.nth(24)
    target.scroll_into_view_if_needed()
    target.locator(".taste-checkbox").focus()
    anchor = in_view.nth(25)
    anchor_id = anchor.get_attribute("data-flavor-id")
    anchor = page.locator(f'[data-flavor-id="{anchor_id}"]')
    before = anchor.evaluate("(e) => e.getBoundingClientRect().top")
    page.keyboard.press("Space")
    assert page.evaluate("window.scrollY") > 500
    assert abs(anchor.evaluate("(e) => e.getBoundingClientRect().top") - before) < 8
    assert anchor.locator(".taste-checkbox").evaluate("(e) => e === document.activeElement")
    page.keyboard.press("Space")
    assert page.evaluate("window.scrollY") > 500
    assert page.locator("#tried-count").inner_text() == "2"
    assert page.locator("#catalog-view").input_value() == "year"
    assert page.locator("#tasting-filter").input_value() == "untried"

    # Enough tasted rows to make the list scrollable; seed stable IDs.
    page.evaluate("(ids) => localStorage.setItem('oreo-flavor-tasting:tried:v1', JSON.stringify(ids))",
                  [f["id"] for f in entries[:min(40, len(entries))]])
    page.reload()
    page.locator("#tasting-filter").select_option("tried")
    rows = page.locator("[data-flavor-id]:visible")
    target = rows.nth(24)
    target.scroll_into_view_if_needed()
    target.locator(".taste-checkbox").focus()
    anchor_id = rows.nth(25).get_attribute("data-flavor-id")
    anchor = page.locator(f'[data-flavor-id="{anchor_id}"]')
    before = anchor.evaluate("(e) => e.getBoundingClientRect().top")
    page.keyboard.press("Space")
    assert page.evaluate("window.scrollY") > 500
    assert abs(anchor.evaluate("(e) => e.getBoundingClientRect().top") - before) < 8
    assert anchor.locator(".taste-checkbox").evaluate("(e) => e === document.activeElement")
    assert page.locator("#tasting-filter").input_value() == "tried"
    assert page.locator("#tried-count").inner_text() == str(min(40, len(entries)) - 1)


def journal_smoke(page, entries, width):
    first = entries[0]["id"]
    row = page.locator(f'[data-flavor-id="{first}"]')
    page.locator("#reset-filters").click()
    row.locator(".journal-edit").click()
    dialog = page.locator("#journal-dialog")
    assert dialog.is_visible()
    assert page.evaluate("document.querySelector('#journal-dialog').getBoundingClientRect().width <= window.innerWidth")
    page.locator("#journal-save").click()
    assert page.locator("#journal-error").is_visible(), "An empty entry is not saved"
    page.locator("#rating-up").check()
    page.locator("#journal-date").fill("2026-12-01")
    page.locator("#journal-buy").select_option("yes")
    page.locator("#journal-notes").fill("Loved the creme! <b>Plain text</b>")
    page.locator("#journal-save").click()
    assert not dialog.is_visible()
    assert "Thumbs up" in row.locator(".journal-summary").inner_text()
    assert "Would buy again" in row.locator(".journal-summary").inner_text()
    page.reload()
    row.locator(".journal-edit").click()
    assert page.locator("#rating-up").is_checked()
    assert page.locator("#journal-date").input_value() == "2026-12-01"
    assert page.locator("#journal-buy").input_value() == "yes"
    assert page.locator("#journal-notes").input_value() == "Loved the creme! <b>Plain text</b>"
    page.locator("#journal-notes").fill("Unsaved edit")
    page.locator("#journal-cancel").click()
    row.locator(".journal-edit").click()
    assert "Plain text" in page.locator("#journal-notes").input_value()
    page.locator("#rating-down").check()
    page.locator("#journal-notes").fill("Updated review")
    page.locator("#journal-save").click()
    page.locator("#journal-filter").select_option("favorites")
    assert visible_ids(page) == [first]
    page.locator("#catalog-view").select_option("year")
    assert visible_ids(page) == [first]
    page.locator("#journal-filter").select_option("disliked")
    assert visible_ids(page) == [first]
    page.locator("#reset-filters").click()
    assert len(visible_ids(page)) == len(entries)
    # Checkmark reset remains independent from private notes.
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#reset-progress").click()
    page.reload()
    assert page.locator("#tried-count").inner_text() == "0"
    assert "Thumbs down" in row.locator(".journal-summary").inner_text()
    row.locator(".journal-edit").click()
    assert page.locator("#journal-notes").input_value() == "Updated review"
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.locator("#journal-delete").click()
    assert dialog.is_visible()
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#journal-delete").click()
    assert not dialog.is_visible()
    page.reload()
    assert row.locator(".journal-edit").inner_text() == "Add tasting notes"
    page.locator("#journal-filter").select_option("recorded")
    assert page.locator("#empty").is_visible()
    print(f"{width}px: journal creation, editing, cancellation, filtering, reset independence and deletion passed.")


def upload(page, payload):
    page.locator("#progress-file").set_input_files({
        "name": "progress.json",
        "mimeType": "application/json",
        "buffer": payload,
    })
    page.wait_for_function("!document.querySelector('#import-progress').disabled")

def checkmark(page, flavor_id):
    return page.locator(f'[data-flavor-id="{flavor_id}"] .taste-checkbox')

def backup_smoke(browser, url, catalog):
    entries = catalog["flavors"]
    first, second = entries[0]["id"], entries[1]["id"]
    future = "oreo-future-backup-test"
    storage_key = "oreo-flavor-tasting:tried:v1"

    with browser.new_context(accept_downloads=True) as context:
        page = context.new_page()
        page.goto(url)
        checkmark(page, first).check()
        assert page.locator("#percent").inner_text() == f"{int(100 / len(entries) + 0.5)}%"
        page.locator(f'[data-flavor-id="{first}"] .journal-edit').click()
        page.locator("#rating-up").check()
        page.locator("#journal-notes").fill("Exported review")
        page.locator("#journal-save").click()
        with page.expect_download() as download_info:
            page.locator("#export-progress").click()
        download = download_info.value
        assert download.suggested_filename == "oreo-tasting-progress.json"
        backup = json.loads(download.path().read_text(encoding="utf-8"))
        assert backup == {"format": "oreo-flavor-tasting", "version": 2, "triedIds": [first],
                          "journal": {first: {"rating": "up", "date": "", "notes": "Exported review", "buyAgain": ""}}}

    with browser.new_context() as context:
        page = context.new_page()
        page.goto(url)
        checkmark(page, second).check()
        backup["triedIds"].extend([first, future])
        backup["journal"][future] = {"rating": None, "date": "", "notes": "Future entry", "buyAgain": "no"}
        upload(page, json.dumps(backup).encode())
        assert "2 new checkmarks" in page.locator("#backup-status").inner_text()
        assert checkmark(page, first).is_checked() and checkmark(page, second).is_checked()
        assert page.locator("#tried-count").inner_text() == "2"
        upload(page, json.dumps(backup).encode())
        assert "0 new checkmarks" in page.locator("#backup-status").inner_text()
        page.locator(f'[data-flavor-id="{first}"] .journal-edit').click()
        assert page.locator("#journal-notes").input_value() == "Exported review"
        page.locator("#journal-notes").fill("Local edit")
        page.locator("#journal-save").click()
        upload(page, json.dumps(backup).encode())
        assert "1 conflicting journal entries skipped" in page.locator("#backup-status").inner_text()
        # Old backups remain valid and cannot alter the journal.
        upload(page, json.dumps({"format": "oreo-flavor-tasting", "version": 1, "triedIds": [first]}).encode())
        assert "Existing progress and notes kept" in page.locator("#backup-status").inner_text()
        invalid_record = {"format": "oreo-flavor-tasting", "version": 2, "triedIds": ["oreo-must-not-import"], "journal":
                          {first: {"rating": "invalid", "date": "2026-02-30", "notes": "invalid", "buyAgain": ""}}}
        for invalid in [b"not json", b'{"format":"oreo-flavor-tasting","version":2,"triedIds":[]}',
                        b'{"format":"oreo-flavor-tasting","version":1,"triedIds":["not an id"]}',
                        json.dumps(invalid_record).encode(), b"x" * (1024 * 1024 + 1)]:
            upload(page, invalid)
            assert "No changes were made" in page.locator("#backup-status").inner_text()
            assert page.locator("#tried-count").inner_text() == "2"
        page.reload()
        assert checkmark(page, first).is_checked() and checkmark(page, second).is_checked()
        assert set(page.evaluate("(key) => JSON.parse(localStorage.getItem(key))", storage_key)) == {first, second, future}
        journal = page.evaluate("JSON.parse(localStorage.getItem('oreo-flavor-tasting:journal:v1'))")
        assert journal[first]["notes"] == "Local edit" and journal[future]["notes"] == "Future entry"
        page.once("dialog", lambda dialog: dialog.accept())
        page.locator("#reset-progress").click()
        page.reload()
        assert page.locator("#tried-count").inner_text() == "0"
        assert page.evaluate("(key) => JSON.parse(localStorage.getItem(key))", storage_key) == []

    # Serve a simulated older catalog, then refresh to the current catalog.
    # The added entry must increase the denominator, without losing previous marks.
    with browser.new_context() as context:
        page = context.new_page()
        def older_catalog(route):
            response = route.fetch()
            script = f"<script>document.querySelector('[data-flavor-id={second}]').remove();document.querySelector('#progress').max={len(entries)-1};</script>"
            route.fulfill(response=response, body=response.text() + script)
        page.route(url, older_catalog)
        page.goto(url)
        assert page.locator("[data-flavor-id]").count() == len(entries) - 1
        checkmark(page, first).check()
        page.unroute(url, older_catalog)
        page.reload()
        assert page.locator("[data-flavor-id]").count() == len(entries)
        assert checkmark(page, first).is_checked()
        assert not checkmark(page, second).is_checked()
        assert page.locator("#progress").get_attribute("max") == str(len(entries))
        assert page.locator("#tried-count").inner_text() == "1"
    print("Verified backup download, cross-browser merge, duplicate/invalid/oversized files, retained unknown IDs, reset persistence and catalog growth.")


def share_smoke(browser, url, catalog, width, height):
    entries = catalog["flavors"]
    first, second = entries[0]["id"], entries[1]["id"]
    secret = "PRIVATE tasting notes must not be shared"
    with browser.new_context(viewport={"width": width, "height": height},
                             is_mobile=width < 500, has_touch=width < 500,
                             accept_downloads=True) as context:
        # Simulate the real native/clipboard APIs without opening OS share targets.
        context.add_init_script("""
        window.shareCalls = [];
        window.copied = [];
        Object.defineProperty(navigator, 'share', {configurable: true, value: async (data) => {
            window.shareCalls.push(data);
            if (window.failShare) throw new DOMException('cancel', 'AbortError');
        }});
        Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {
            writeText: async (text) => { window.copied.push(text); }
        }});
        """)
        page = context.new_page()
        page.goto(url)
        canonical = page.locator('link[rel="canonical"]').get_attribute("href")
        assert page.evaluate("window.shareCalls.length") == 0
        page.locator("#open-share").click()
        assert "0 of " + str(len(entries)) in page.locator("#share-text").input_value()
        assert page.evaluate("window.shareCalls.length") == 0
        page.locator("#close-share").click()

        page.evaluate("""data => {
            localStorage.setItem('oreo-flavor-tasting:tried:v1', JSON.stringify([data.first, data.second, 'oreo-unknown-share-test']));
            localStorage.setItem('oreo-flavor-tasting:journal:v1', JSON.stringify({
                [data.first]: {rating: 'up', date: '2026-12-03', notes: data.secret, buyAgain: 'yes'}
            }));
        }""", {"first": first, "second": second, "secret": secret})
        page.reload()
        page.locator("#tasting-filter").select_option("untried")  # share uses entire current catalog
        page.locator("#open-share").click()
        share = page.locator("#share-dialog")
        assert share.is_visible()
        assert share.evaluate("(e) => e.getBoundingClientRect().width <= window.innerWidth")
        text = page.locator("#share-text").input_value()
        percent = int(2 * 100 / len(entries) + 0.5)
        assert f"2 of {len(entries)} Oreo flavors ({percent}%)" in text
        assert canonical in text and secret not in text and first not in text and "2026-12-03" not in text
        assert page.locator("#share-card").is_visible()
        assert f"2 of {len(entries)} flavors tasted" in page.locator("#share-card").get_attribute("aria-label")
        assert page.evaluate("window.shareCalls.length === 0 && window.copied.length === 0")
        first_png = page.locator("#share-card").evaluate("(e) => e.toDataURL()")
        page.locator("#native-share").click()
        calls = page.evaluate("window.shareCalls")
        assert len(calls) == 1 and calls[0]["url"] == canonical
        assert secret not in json.dumps(calls) and first not in json.dumps(calls)
        page.evaluate("window.failShare = true")
        page.locator("#native-share").click()
        assert "canceled" in page.locator("#share-status").inner_text()
        assert page.evaluate("window.copied.length") == 0
        page.locator("#copy-share").click()
        assert page.evaluate("window.copied") == [text]
        assert "copied" in page.locator("#share-status").inner_text()
        with page.expect_download() as event:
            page.locator("#download-share").click()
        download = event.value
        assert download.suggested_filename == "oreo-collection-progress.png"
        data = download.path().read_bytes()
        assert data.startswith(b"\x89PNG\r\n\x1a\n")
        assert struct.unpack(">II", data[16:24]) == (1200, 630)
        page.locator("#close-share").click()
        page.evaluate("""() => localStorage.setItem('oreo-flavor-tasting:journal:v1', '{}')""")
        page.reload()
        page.locator("#open-share").click()
        assert page.locator("#share-text").input_value() == text
        assert page.locator("#share-card").evaluate("(e) => e.toDataURL()") == first_png, "Journal changes must not affect card pixels"
        page.locator("#close-share").click()
        page.once("dialog", lambda dialog: dialog.accept())
        page.locator("#reset-progress").click()
        page.locator("#open-share").click()
        assert f"0 of {len(entries)}" in page.locator("#share-text").input_value()
        print(f"{width}px: verified share preview, full-catalog counts, opt-in native and copy, PNG dimensions, journal privacy and reset.")

    with browser.new_context(viewport={"width": width, "height": height}) as context:
        context.add_init_script("""
        Object.defineProperty(navigator, 'share', {configurable: true, value: undefined});
        Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {writeText: async () => { throw Error('restricted'); }}});
        """)
        page = context.new_page()
        page.goto(url)
        page.locator("#open-share").click()
        assert not page.locator("#native-share").is_visible()
        page.locator("#copy-share").click()
        assert "Copy the selected text" in page.locator("#share-status").inner_text()
        assert page.locator("#share-text").evaluate("(e) => e.selectionStart === 0 && e.selectionEnd === e.value.length")
        print(f"{width}px: verified manual copy fallback without Web Share or clipboard permission.")


def theme_print_smoke(browser, url, catalog, width, height):
    entries = catalog["flavors"]
    with browser.new_context(viewport={"width": width, "height": height},
                             color_scheme="dark") as context:
        page = context.new_page()
        page.goto(url)
        theme = page.locator("#theme-select")
        assert theme.input_value() == "system"
        assert page.locator("html").evaluate("(e) => getComputedStyle(e).colorScheme") == "dark"
        assert not page.locator("#print-view").is_visible()
        # Native keyboard selection and persistent explicit overrides.
        theme.focus()
        theme.press("Home")
        theme.press("ArrowDown")
        assert theme.input_value() == "light"
        assert page.locator("html").evaluate("(e) => getComputedStyle(e).colorScheme") == "light"
        page.reload()
        assert theme.input_value() == "light"
        assert page.locator("html").evaluate("(e) => getComputedStyle(e).colorScheme") == "light"

        for appearance in ("light", "dark"):
            theme.select_option(appearance)
            assert page.locator("html").evaluate("(e) => getComputedStyle(e).colorScheme") == appearance
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            # Computed colors, including links, buttons, fields, notices, and selected ratings.
            def contrast(selector, backdrop, minimum=4.5):
                ratio = page.evaluate("""([selector, backdrop]) => {
                    const fg = getComputedStyle(document.querySelector(selector)).color;
                    const bg = getComputedStyle(document.querySelector(backdrop)).backgroundColor;
                    function luminance(color) {
                        const rgb = color.match(/[0-9.]+/g).slice(0,3).map(Number).map(v => {
                            v /= 255;
                            return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
                        });
                        return .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2];
                    }
                    const a = luminance(fg), b = luminance(bg);
                    return (Math.max(a,b) + .05) / (Math.min(a,b) + .05);
                }""", [selector, backdrop])
                assert ratio >= minimum, f"{appearance}: {selector} contrast {ratio:.2f}"
            contrast("body", "body")
            contrast(".hero-copy > p", "body")
            contrast(".percentage", ".progress-card")
            contrast(".secondary", ".secondary")
            contrast(".primary", ".primary")
            contrast("#search", "#search")
            contrast(".metadata", ".collection")
            contrast(".sources summary", ".collection")
            contrast(".site-header nav a", ".site-header")
            contrast("#theme-select", "#theme-select")
            contrast(".notice", ".notice")
            contrast(".danger", "body")
            page.locator(".journal-edit").first.click()
            page.locator("#rating-up").check()
            contrast(".rating-option:has(input:checked)", ".rating-option:has(input:checked)")
            contrast("#journal-notes", "#journal-notes")
            page.locator("#journal-cancel").click()
            page.locator("#open-share").click()
            contrast("#share-text", "#share-text")
            page.locator("#close-share").click()

        page.reload()
        assert theme.input_value() == "dark"
        page.emulate_media(color_scheme="light")
        assert page.locator("html").evaluate("(e) => getComputedStyle(e).colorScheme") == "dark"
        theme.select_option("system")
        assert page.locator("html").evaluate("(e) => getComputedStyle(e).colorScheme") == "light"
        page.emulate_media(color_scheme="dark")
        assert page.locator("html").evaluate("(e) => getComputedStyle(e).colorScheme") == "dark"

        page.locator(".taste-checkbox").first.check()
        page.locator(".journal-edit").first.click()
        page.locator("#journal-notes").fill("PRIVATE PRINT TEST")
        page.locator("#journal-save").click()
        page.locator("#catalog-view").select_option("year")
        page.locator("#search").fill("nonexistent-cookie-zzzzzz")
        assert page.locator("#empty").is_visible()
        page.evaluate("window.print = () => { window.printCalled = true; }")
        print_button = page.locator("#print-checklist")
        print_button.focus()
        print_button.press("Enter")
        assert page.evaluate("window.printCalled")
        page.emulate_media(media="print")
        assert page.locator("#print-view").is_visible()
        assert not page.locator(".site-header").is_visible()
        assert not page.locator(".catalog").is_visible()
        assert not page.locator(".site-footer").is_visible()
        assert page.locator("[data-print-id]:visible").count() == len(entries)
        assert page.locator("[data-print-id]").evaluate_all(
            "(rows) => rows.map(row => row.dataset.printId)") == [f["id"] for f in entries]
        assert page.locator(".print-collection h2").all_text_contents() == [c["title"] for c in catalog["categories"]]
        assert page.locator('[data-print-id][data-checked="true"]').count() == 1
        assert page.locator("#print-progress").inner_text() == f"1 of {len(entries)} flavors tasted"
        assert "PRIVATE PRINT TEST" not in page.locator("#print-view").inner_text()
        assert page.locator("#print-view").evaluate("(e) => getComputedStyle(e).color") == "rgb(0, 0, 0)"
        assert page.locator('[data-checked="true"] .print-box').evaluate(
            "(e) => getComputedStyle(e, '::after').borderRightWidth") != "0px"
        if width == 1440:
            pdf = page.pdf(format="Letter", print_background=False)
            assert pdf.startswith(b"%PDF") and len(pdf) > 10000
        page.emulate_media(media="screen")
        assert page.locator("#empty").is_visible()
        assert page.locator("#catalog-view").input_value() == "year"
        assert not page.locator("#print-view").is_visible()
        print(f"{width}px: verified theme contrast, system changes, keyboard selection, persistence and full print checklist.")


def achievement_smoke(browser, url, catalog, width, height):
    entries = catalog["flavors"]
    ids = [f["id"] for f in entries]
    verified = {}
    for f in entries:
        if f["country"] and f["market"] and f["reference_scope"] == "entry" and f["references"]:
            verified.setdefault(f["country"], f["id"])
    key = "oreo-flavor-tasting:tried:v1"
    milestones = {"cookie-rookie": 5, "explorer": 15, "collector": 25, "master": 50, "legend": 100}
    unknown = "oreo-future-achievement-test"
    with browser.new_context(viewport={"width": width, "height": height}, color_scheme="dark") as context:
        context.add_init_script("""window.badgeCopies = [];
        Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {
            writeText: async text => { if (window.denyBadgeCopy) throw Error('denied'); window.badgeCopies.push(text); }
        }});""")
        page = context.new_page()
        page.goto(url)
        assert page.locator("#achievement-count").inner_text() == "0 of 6 unlocked"
        assert not page.locator("#achievements").get_attribute("open")
        page.locator("#achievements summary").press("Enter")
        assert page.locator(".achievement:visible").count() == 6
        assert page.locator(".achievement-share:disabled").count() == 6
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

        def seed(selected):
            page.evaluate("([key, ids]) => localStorage.setItem(key, JSON.stringify(ids))", [key, selected])
            page.reload()
            page.locator("#achievements summary").click()

        def card(name):
            return page.locator(f'[data-achievement="{name}"]')

        # Check both sides of every threshold, with an unknown saved ID ignored.
        amounts = sorted({n for goal in milestones.values() for n in (goal-1, goal)}) if width == 1440 else [4, 5]
        for count in amounts:
            if count > len(ids):
                continue
            seed(ids[:count] + [unknown])
            for name, goal in milestones.items():
                assert card(name).get_attribute("data-unlocked") == str(count >= goal).lower()
                assert card(name).locator("progress").evaluate("(e) => e.value") == min(count, goal)
                assert card(name).locator(".achievement-share").is_enabled() == (count >= goal)
        # Same market is counted once; a legacy-only entry and unknown ID do not add markets.
        chosen = list(verified.values())[:4]
        legacy = next((f["id"] for f in entries if f["reference_scope"] != "entry"), None)
        repeated = next((f["id"] for f in entries if f["country"] in list(verified)[:4] and f["reference_scope"] == "entry" and f["id"] not in chosen), None)
        seed(chosen + [x for x in (legacy, repeated, unknown) if x])
        assert card("global-collector").locator("progress").evaluate("(e) => e.value") == len(chosen)
        assert card("global-collector").get_attribute("data-unlocked") == "false"
        if len(verified) >= 5:
            fifth = list(verified.values())[4]
            checkmark(page, fifth).check()
            assert card("global-collector").get_attribute("data-unlocked") == "true"
            checkmark(page, fifth).uncheck()
            assert card("global-collector").get_attribute("data-unlocked") == "false"
            upload(page, json.dumps({"format":"oreo-flavor-tasting","version":1,"triedIds":[fifth]}).encode())
            assert card("global-collector").get_attribute("data-unlocked") == "true"

        seed(ids[:5] + [unknown])
        page.evaluate("""id => localStorage.setItem('oreo-flavor-tasting:journal:v1', JSON.stringify({
            [id]: {rating:'up', date:'2026-12-03', notes:'PRIVATE ACHIEVEMENT TEST', buyAgain:'yes'}
        }))""", ids[0])
        page.reload()
        page.locator("#achievements summary").click()
        page.locator("#search").fill("nonexistent-cookie-zzzzzz")
        assert card("cookie-rookie").get_attribute("data-unlocked") == "true"
        assert page.evaluate("window.badgeCopies.length") == 0
        button = card("cookie-rookie").locator(".achievement-share")
        button.press("Enter")
        dialog = page.locator("#achievement-dialog")
        assert dialog.is_visible()
        canonical = page.locator('link[rel="canonical"]').get_attribute("href")
        markdown = page.locator("#achievement-markdown").input_value()
        assert markdown == f"[![Oreo collector: Cookie Rookie]({canonical}badges/cookie-rookie.svg)]({canonical})"
        page.locator("#achievement-badge-preview").evaluate("(e) => e.decode()")
        assert "PRIVATE ACHIEVEMENT TEST" not in markdown and ids[0] not in markdown
        page.locator("#copy-achievement").click()
        assert page.evaluate("window.badgeCopies") == [markdown]
        page.evaluate("window.denyBadgeCopy = true")
        page.locator("#copy-achievement").click()
        assert "Copy the selected Markdown" in page.locator("#achievement-share-status").inner_text()
        assert page.locator("#achievement-markdown").evaluate("(e) => e.selectionStart === 0 && e.selectionEnd === e.value.length")
        page.locator("#close-achievement").click()
        page.emulate_media(media="print")
        assert not page.locator("#achievements").is_visible()
        page.emulate_media(media="screen")
        page.once("dialog", lambda d: d.accept())
        page.locator("#reset-progress").click()
        assert page.locator("#achievement-count").inner_text() == "0 of 6 unlocked"
        assert page.locator(".achievement-share:disabled").count() == 6
        print(f"{width}px: verified achievement thresholds, distinct sourced markets, privacy, badge Markdown, copy fallback and reset.")

    # A saved check for an entry absent from an older catalog must count only when it appears.
    if width == 1440 and len(ids) >= 5:
        with browser.new_context() as context:
            context.add_init_script(f"localStorage.setItem({json.dumps(key)}, {json.dumps(json.dumps(ids[:5]))})")
            page = context.new_page()
            def older(route):
                response = route.fetch()
                route.fulfill(response=response, body=response.text() + f"<script>document.querySelector('[data-flavor-id={ids[4]}]').remove();</script>")
            page.route(url, older)
            page.goto(url)
            assert page.locator('[data-achievement="cookie-rookie"]').get_attribute("data-unlocked") == "false"
            page.unroute(url, older)
            page.reload()
            assert page.locator('[data-achievement="cookie-rookie"]').get_attribute("data-unlocked") == "true"


def external_link_smoke(browser, url, catalog, width, height):
    with browser.new_context(viewport={"width": width, "height": height},
                             is_mobile=width < 500, has_touch=width < 500) as context:
        page = context.new_page()
        page.goto(url)
        entries = catalog["flavors"]
        first = entries[0]["id"]
        checkmark(page, first).check()
        page.locator("#tasting-filter").select_option("untried")
        page.locator("#search").fill("United States")
        page.locator("#catalog-view").select_option("year")
        visible = visible_ids(page)
        assert len(visible) > 20
        row = page.locator(f'[data-flavor-id="{visible[24]}"]')
        row.locator(".sources summary").click()
        link = row.locator(".sources a").first
        assert link.get_attribute("target") == "_blank"
        assert {"noopener", "noreferrer"} <= set(link.get_attribute("rel").split())
        assert link.locator(".external-link-icon").get_attribute("aria-hidden") == "true"
        assert "opens in a new tab" in link.locator(".visually-hidden").text_content()
        destination = link.get_attribute("href")
        # Stub the external destination without contacting the third-party site.
        seen = []
        def intercept(route):
            seen.append(route.request.headers)
            route.fulfill(status=200, content_type="text/html", body="<html><title>External source test</title><p>External source test</p></html>")
        context.route(lambda address: urlsplit(address).netloc == urlsplit(destination).netloc, intercept)
        link.scroll_into_view_if_needed()
        y = page.evaluate("window.scrollY")
        assert y > 500
        before = link.bounding_box()["y"]
        with page.expect_popup() as popup_event:
            if width < 500:
                link.tap()
            else:
                link.press("Enter")
        popup = popup_event.value
        popup.wait_for_load_state()
        assert popup.title() == "External source test"
        assert popup.evaluate("window.opener === null && document.referrer === ''")
        assert seen and all("referer" not in headers for headers in seen)
        popup.close()
        assert page.url == url
        assert abs(page.evaluate("window.scrollY") - y) < 8
        assert abs(link.bounding_box()["y"] - before) < 8
        assert page.locator("#tasting-filter").input_value() == "untried"
        assert page.locator("#search").input_value() == "United States"
        assert page.locator("#catalog-view").input_value() == "year"
        assert visible_ids(page) == visible
        assert page.locator("#tried-count").inner_text() == "1"
        assert page.evaluate("key => JSON.parse(localStorage.getItem(key))", "oreo-flavor-tasting:tried:v1") == [first]
        assert row.locator(".sources").get_attribute("open") is not None
        # The site's skip link stays in the same tab and navigates to the catalog.
        skip = page.locator(".skip-link")
        assert skip.get_attribute("target") is None
        skip.focus()
        skip.press("Enter")
        assert urlsplit(page.url).fragment == "catalog"
        assert len(context.pages) == 1
        assert page.locator("#search").input_value() == "United States"
        assert page.locator("#tried-count").inner_text() == "1"
        print(f"{width}px: verified external popup, no opener/referrer, preserved scroll/filter/checkmarks, and same-tab anchor.")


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
                        share_smoke(browser, url, catalog, width, height)
                        theme_print_smoke(browser, url, catalog, width, height)
                        achievement_smoke(browser, url, catalog, width, height)
                        external_link_smoke(browser, url, catalog, width, height)
                    backup_smoke(browser, url, catalog)
                    context = browser.new_context(java_script_enabled=False)
                    page = context.new_page()
                    page.goto(url)
                    assert page.locator("[data-flavor-id]:visible").count() == len(catalog["flavors"])
                    assert page.locator("noscript p").is_visible()
                    assert page.locator(".taste-checkbox").first.is_disabled()
                    assert not page.locator(".journal-edit").first.is_visible()
                    assert not page.locator("#open-share").is_visible()
                    assert not page.locator("#theme-controls").is_visible()
                    assert not page.locator("#achievements").is_visible()
                    assert page.locator(".star-link").get_attribute("target") == "_blank"
                    assert page.locator(".star-link").get_attribute("rel") == "noopener noreferrer"
                    page.emulate_media(color_scheme="dark")
                    assert page.locator("html").evaluate("(e) => getComputedStyle(e).colorScheme") == "dark"
                    page.emulate_media(media="print")
                    assert page.locator("[data-print-id]:visible").count() == len(catalog["flavors"])
                    assert page.locator('[data-checked="true"]').count() == 0
                    context.close()
                    print("No JavaScript: full read-only catalog remains visible.")
                    context = browser.new_context()
                    context.add_init_script("Object.defineProperty(window, 'localStorage', {get() {throw new Error('blocked');}});")
                    page = context.new_page()
                    page.goto(url)
                    assert page.locator("#storage-notice").is_visible()
                    page.locator("#theme-select").select_option("dark")
                    assert page.locator("html").evaluate("(e) => getComputedStyle(e).colorScheme") == "dark"
                    page.locator(".taste-checkbox").first.check()
                    assert page.locator("#tried-count").inner_text() == "1"
                    page.locator(".journal-edit").first.click()
                    page.locator("#journal-notes").fill("Session-only notes")
                    page.locator("#journal-save").click()
                    assert "Notes saved" in page.locator(".journal-summary").first.inner_text()
                    assert page.locator("#storage-notice").is_visible()
                    context.close()
                    print("Blocked storage: clear notice and session-only progress.")
                finally:
                    browser.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()

"""Validate the upstream Markdown catalog without third-party packages."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import unicodedata
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ENTRY = re.compile(r"^- \[ \] (\S(?:.*\S)?)$")
LINK = re.compile(r"(?<!!)\[[^\]\n]+\]\(([^)\s]+)\)")
YEAR = re.compile(r"[0-9]{4}")
ORDERED = {
    "Seasonal & limited editions",
    "Collaborations",
    "International & regional flavors",
}


def normalized(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def validate(text, root):
    errors = []
    seen = {}
    urls = set()
    section = None
    sections = set()
    section_entries = 0
    section_sources = 0
    previous = None
    count = 0

    def problem(line, message):
        errors.append(f"flavors.md:{line}: {message}")

    def finish_section(line):
        if section is None:
            return
        if not section_entries:
            problem(line, f"Category '{section}' contains no flavors.")
        if not section_sources:
            problem(line, f"Category '{section}' needs an HTTP(S) source link.")

    for line_no, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            finish_section(line_no)
            section = line[3:].strip()
            if not section or normalized(section) in sections:
                problem(line_no, "Empty or duplicate category.")
            sections.add(normalized(section))
            section_entries = section_sources = 0
            previous = None
            continue
        if line == "---":
            finish_section(line_no)
            section = None
            continue
        for target in LINK.findall(line):
            try:
                parsed = urlsplit(target)
                if parsed.scheme in ("http", "https"):
                    if not parsed.hostname or parsed.username or parsed.password:
                        raise ValueError("invalid public URL")
                    urls.add(target)
                    if section is not None:
                        section_sources += 1
                elif parsed.scheme or parsed.netloc:
                    raise ValueError("use HTTP(S) or a repository-relative link")
                elif parsed.path:
                    file = (root / unquote(parsed.path)).resolve()
                    if not file.is_relative_to(root.resolve()) or not file.exists():
                        raise ValueError("repository link does not exist")
            except ValueError as exc:
                problem(line_no, f"Invalid link {target!r}: {exc}")
        if not re.match(r"^\s*(?:[-*+]|\d+\.)\s", line):
            continue
        match = ENTRY.fullmatch(line)
        if not match:
            problem(line_no, "Use an unchecked '- [ ] Flavor Name' entry.")
            continue
        if section is None:
            problem(line_no, "Flavor must belong to a category.")
            continue
        section_entries += 1
        count += 1
        parts = [part.strip() for part in match.group(1).split(" — ")]
        name = parts[0]
        metadata = parts[1:]
        region = "US"
        if not name or "—" in name or any(not part for part in metadata) or len(metadata) > 2:
            problem(line_no, "Use Flavor Name — Country/Region — Year (optional metadata).")
            continue
        if metadata:
            if YEAR.fullmatch(metadata[0]):
                if len(metadata) != 1:
                    problem(line_no, "Year must come last.")
            else:
                region = metadata[0]
                if not any(char.isalpha() for char in region):
                    problem(line_no, "Region must be a name, or year must have four digits.")
                if len(metadata) == 2 and not YEAR.fullmatch(metadata[1]):
                    problem(line_no, "Release year must have four digits.")
        region_key = normalized(region)
        if region_key in {"us", "u.s.", "usa", "u.s.a.", "united states", "united states of america"}:
            region_key = "us"
        key = (normalized(name), region_key)
        if key in seen:
            problem(line_no, f"Duplicate flavor/region: {name} ({region}); first listed on line {seen[key]}.")
        else:
            seen[key] = line_no
        if section in ORDERED:
            sort_key = normalized(name)
            if previous is not None and sort_key < previous:
                problem(line_no, f"'{name}' is out of alphabetical order in {section}.")
            previous = sort_key

    finish_section(len(text.splitlines()) or 1)
    if not count:
        problem(1, "No flavors found.")
    return errors, count, urls


def audit_url(url):
    try:
        request = Request(url, headers={"User-Agent": "OreoCatalogLinkAudit/1.0"})
        with urlopen(request, timeout=10) as response:
            if response.status >= 400:
                return f"{response.status}: {url}"
    except Exception as exc:
        return f"{url}: {exc}"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-links", action="store_true", help="Advisory remote source link check.")
    args = parser.parse_args()
    errors, count, urls = validate((ROOT / "flavors.md").read_text(encoding="utf-8"), ROOT)
    if errors:
        for error in errors:
            print(error)
        return 1
    print(f"Validated {count} flavors and {len(urls)} unique external URLs.")
    if args.audit_links:
        with ThreadPoolExecutor(max_workers=5) as pool:
            failures = [result for result in pool.map(audit_url, sorted(urls)) if result]
        for failure in failures:
            print(f"WARNING: {failure}")
        print(f"Source audit: {len(failures)} URL(s) need manual verification.")
        print("Timeouts, access restrictions, and temporary outages are advisory.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

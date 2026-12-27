"""Sort alphabetical Oreo checklist categories without changing tasting status."""
import argparse
from pathlib import Path
import re

if __package__:
    from .validate_catalog import ORDERED, normalized
else:
    from validate_catalog import ORDERED, normalized

ROOT = Path(__file__).resolve().parents[1]
ENTRY = re.compile(r"^- \[[ xX]\] (.+)$")
# Older contribution branches sometimes append their source to the year.
INLINE_SOURCE = re.compile(r" · (\[source\]\(https?://[^)\s]+\))$", re.IGNORECASE)
BOUNDARY = re.compile(r"^#{1,6}\s|^---\s*$")


def sort_catalog(text):
    """Sort entry blocks, preserving headings, prose, checkbox state and sources."""
    newline = "\r\n" if "\r\n" in text and "\n" not in text.replace("\r\n", "") else "\n"
    final_newline = text.endswith("\n")
    lines = text.splitlines()
    output = []
    section = None
    slots = []
    blocks = []

    def flush():
        if section in ORDERED:
            blocks.sort(key=lambda block: normalized(
                ENTRY.fullmatch(block[0]).group(1).split(" — ", 1)[0]
            ))
        for slot in slots:
            if slot is None:
                output.extend(blocks.pop(0))
            else:
                output.append(slot)
        slots.clear()
        blocks.clear()

    i = 0
    while i < len(lines):
        line = lines[i]
        if BOUNDARY.match(line):
            flush()
            section = line[3:].strip() if line.startswith("## ") else None
            output.append(line)
            i += 1
            continue
        if section is not None and ENTRY.fullmatch(line):
            source = INLINE_SOURCE.search(line)
            block = [line[:source.start()], "  Source: " + source.group(1)] if source else [line]
            i += 1
            # Indented Markdown continuations belong to the preceding entry.
            while i < len(lines) and lines[i].strip() and lines[i].startswith(("  ", "\t")):
                block.append(lines[i])
                i += 1
            blocks.append(block)
            slots.append(None)
            continue
        slots.append(line)
        i += 1
    flush()
    return newline.join(output) + (newline if final_newline else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check formatting without editing the file.")
    parser.add_argument("--path", type=Path, default=ROOT / "flavors.md",
                        help="Path to the catalog Markdown file.")
    args = parser.parse_args()
    if args.path.is_symlink() or not args.path.is_file():
        parser.error("Catalog must be a regular file (not a symlink).")
    original = args.path.read_bytes().decode("utf-8")
    formatted = sort_catalog(original)
    if original == formatted:
        print("Oreo catalog is correctly formatted.")
        return 0
    if args.check:
        print("Catalog needs formatting. Run: python3 scripts/sort_catalog.py")
        return 1
    args.path.write_bytes(formatted.encode("utf-8"))
    print("Formatted Oreo catalog; checkbox states and entry metadata preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

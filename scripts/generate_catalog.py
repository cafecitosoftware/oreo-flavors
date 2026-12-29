"""Validate canonical JSON, sort it, and regenerate Markdown and CSV exports."""
import argparse
from pathlib import Path
import re
import sys

if __package__:
    from .catalog_data import ROOT, ordered_flavors, read_json, render_csv, render_json, render_markdown, validate
else:
    from catalog_data import ROOT, ordered_flavors, read_json, render_csv, render_json, render_markdown, validate


def generate(root=ROOT, *, check=False, baseline=None):
    json_path = root / "data/flavors.json"
    markdown_path = root / "flavors.md"
    csv_path = root / "data/flavors.csv"
    schema_path = root / "data/flavors.schema.json"
    for path in (json_path, markdown_path, csv_path, schema_path):
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"Not a regular file: {path}")
    data, schema = read_json(json_path), read_json(schema_path)
    errors = validate(data, schema, check_order=check, baseline=baseline)
    if errors:
        return errors
    # Never modify private tasting checkmarks, even outside the upstream repo.
    if markdown_path.exists() and re.search(r"^\s*- \[[xX]\]", markdown_path.read_text(encoding="utf-8"), re.M):
        return ["flavors.md contains personal tasting checkmarks; generation refused. Use a clean contribution branch."]
    data["flavors"] = ordered_flavors(data)
    outputs = {json_path: render_json(data), markdown_path: render_markdown(data), csv_path: render_csv(data)}
    if check:
        return [f"{path.relative_to(root)} is stale; run python3 scripts/generate_catalog.py"
                for path, content in outputs.items() if not path.exists() or path.read_bytes() != content.encode("utf-8")]
    for path, content in outputs.items():
        path.write_bytes(content.encode("utf-8"))
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate without writing files.")
    parser.add_argument("--baseline", type=Path, help="Prior canonical JSON for stable-ID and source checks.")
    args = parser.parse_args()
    try:
        errors = generate(check=args.check, baseline=read_json(args.baseline) if args.baseline else None)
    except (OSError, ValueError) as exc:
        errors = [str(exc)]
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print("Catalog and generated outputs are valid." if args.check else "Generated canonical JSON, Markdown and CSV.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

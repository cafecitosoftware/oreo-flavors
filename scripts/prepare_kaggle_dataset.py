"""Build a reproducible, allowlisted Kaggle package without publishing it."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import parse_qsl, urlsplit

if __package__:
    from .catalog_data import ROOT, read_json, validate, render_csv
    from .generate_catalog import generate
else:
    from catalog_data import ROOT, read_json, validate, render_csv
    from generate_catalog import generate

DATASET = "bertcafecito/oreo-flavors"
REPO = "https://github.com/cafecitosoftware/oreo-flavors"
FILES = {
    "flavors.json": "data/flavors.json",
    "flavors.csv": "data/flavors.csv",
    "flavors.schema.json": "data/flavors.schema.json",
    "LICENSE": "LICENSE",
    "LICENSE-DATA.md": "LICENSE-DATA.md",
}
EXPECTED = set(FILES) | {"data-dictionary.md", "README.md", "source-inventory.json", "version.json", "dataset-metadata.json"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def inventory(data):
    sources = {}
    for entry in data["categories"] + data["flavors"]:
        scope = "flavor" if "category" in entry else "category"
        for ref in entry["references"]:
            parsed = urlsplit(ref["url"])
            # Never package URLs that contain credentials or obvious private tokens.
            forbidden = {"token", "access_token", "api_key", "apikey", "signature", "key", "password"}
            if parsed.username or parsed.password or any(k.lower() in forbidden for k, _ in parse_qsl(parsed.query)):
                raise ValueError("Potentially credential-bearing source URL; review before release.")
            source = sources.setdefault(ref["url"], {"url": ref["url"], "titles": set(), "record_ids": set(), "category_ids": set()})
            source["titles"].add(ref["title"])
            source["record_ids" if scope == "flavor" else "category_ids"].add(entry["id"])
    return [
        {"url": url, "titles": sorted(source["titles"]), "record_ids": sorted(source["record_ids"]),
         "category_ids": sorted(source["category_ids"])}
        for url, source in sorted(sources.items())
    ]


def prepare(root, output, commit, committed_at):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("A full Git commit SHA is required.")
    from datetime import datetime
    if datetime.fromisoformat(committed_at).tzinfo is None:
        raise ValueError("Commit timestamp must include a timezone.")
    errors = generate(root=root, check=True)
    if errors:
        raise ValueError("; ".join(errors))
    data = read_json(root / "data/flavors.json")
    schema = read_json(root / "data/flavors.schema.json")
    if validate(data, schema) or render_csv(data).encode("utf-8") != (root / "data/flavors.csv").read_bytes():
        raise ValueError("Catalog/export mismatch.")
    sources = inventory(data)
    metadata = read_json(root / "kaggle/dataset-metadata.json")
    if metadata.get("id") != DATASET or metadata.get("licenses") != [{"name": "other"}]:
        raise ValueError("Unexpected dataset destination or license. MIT is specified in the description.")
    if any(path.is_symlink() for path in [root / f for f in FILES.values()] + [root / "docs/data-dictionary.md", root / "kaggle/dataset-metadata.json"]):
        raise ValueError("Refusing to package symlinked source files.")
    # A new, dedicated directory prevents accidental disclosure of unrelated files.
    output.mkdir(parents=True, exist_ok=False)
    for name, source in FILES.items():
        shutil.copyfile(root / source, output / name)
    dictionary = (root / "docs/data-dictionary.md").read_text(encoding="utf-8")
    dictionary = dictionary.replace("../data/", f"{REPO}/blob/{commit}/data/").replace("../flavors.md", f"{REPO}/blob/{commit}/flavors.md").replace("../CONTRIBUTING.md", f"{REPO}/blob/{commit}/CONTRIBUTING.md")
    (output / "data-dictionary.md").write_text(dictionary, encoding="utf-8")
    (output / "README.md").write_text(
        f"# Oreo Flavors Around the World\n\n"
        f"Independent fan-maintained catalog, published by Bert Cafecito / Cafecito Software. "
        f"Not affiliated with or endorsed by Mondelēz International.\n\n"
        f"- Canonical snapshot: {REPO}/tree/{commit}\n"
        f"- Live tracker: https://cafecitosoftware.github.io/oreo-flavors/\n"
        f"- Publishing and update instructions: {REPO}/blob/{commit}/docs/kaggle.md\n"
        f"- Records: {len(data['flavors'])}\n\n"
        "Use flavors.csv for analytics, flavors.json for structured access, data-dictionary.md for field meanings, "
        "and source-inventory.json for source attribution. Documented years may describe rereleases. Unknown values "
        "are not estimates, and a release is not proof of current availability. No private tasting records or images are included.\n\n"
        "## License\n\nThe existing MIT terms apply to the authorized project compilation; see LICENSE and LICENSE-DATA.md. "
        "Third-party material and trademarks are excluded from that grant. Cite the source repository and the commit in version.json.\n",
        encoding="utf-8",
    )
    write_json(output / "source-inventory.json", {"unique_urls": len(sources), "reference_scope_counts": dict(Counter(f["reference_scope"] for f in data["flavors"])), "sources": sources})
    metadata["description"] += f" Snapshot Git commit: {commit}; {len(data['flavors'])} catalog records."
    write_json(output / "dataset-metadata.json", metadata)
    write_json(output / "version.json", {
        "dataset": DATASET, "license": "MIT", "source_commit": commit, "commit_timestamp": committed_at,
        "source_url": f"{REPO}/tree/{commit}", "schema_version": data["schema_version"],
        "record_count": len(data["flavors"]), "files_sha256": {p.name: digest(p) for p in sorted(output.iterdir()) if p.name != "dataset-metadata.json"},
    })
    if {p.name for p in output.iterdir()} != EXPECTED:
        raise ValueError("Unexpected package files.")
    print(f"Prepared {len(data['flavors'])} records, {len(sources)} source URLs, {len(EXPECTED)} files at {output}. No upload performed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    committed_at = subprocess.check_output(["git", "show", "-s", "--format=%cI", "HEAD"], cwd=ROOT, text=True).strip()
    # Do not describe modified data as an immutable Git snapshot.
    subprocess.run(["git", "diff", "--exit-code", "HEAD", "--", "data", "flavors.md", "docs/data-dictionary.md", "LICENSE", "LICENSE-DATA.md", "kaggle/dataset-metadata.json"], cwd=ROOT, check=True)
    prepare(ROOT, args.output, commit, committed_at)


if __name__ == "__main__":
    main()

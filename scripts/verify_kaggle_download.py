"""Verify an anonymous Kaggle ZIP matches the exact expected public files."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from urllib.parse import quote
from urllib.request import Request, urlopen
from pathlib import Path
from zipfile import ZipFile, BadZipFile


API = "https://www.kaggle.com/api/v1/datasets"
DATASET = "bertcafecito/oreo-flavors"


def fetch_public(url, limit):
    with urlopen(Request(url, headers={"User-Agent": "oreo-flavors-release-verifier/1.0"}), timeout=20) as response:
        return response.read(limit + 1)


def verify_public_files(package, fetch=fetch_public):
    """A dataset may be public and ready while Kaggle's combined ZIP is unavailable."""
    expected = {p.name for p in package.iterdir() if p.is_file() and p.name != "dataset-metadata.json"}
    try:
        metadata = json.loads(fetch(f"{API}/view/{DATASET}", 1024 * 1024))
        if metadata.get("isPrivate") is not False:
            raise ValueError("Dataset is not confirmed public.")
        listing = json.loads(fetch(f"{API}/list/{DATASET}", 1024 * 1024))
        names = [f["name"] for f in listing["datasetFiles"]]
        if len(names) != len(set(names)) or set(names) != expected or listing.get("nextPageToken"):
            raise ValueError(f"Unexpected public file listing: {sorted(set(names) ^ expected)}")

        def check(name):
            local = (package / name).read_bytes()
            published = fetch(f"{API}/download/{DATASET}/{quote(name, safe='')}", len(local))
            if published != local:
                raise ValueError(f"Published bytes differ: {name}")

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(check, sorted(expected)))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Public individual files not yet verified: {exc}")
        return False
    print(f"Verified {len(expected)} individual files from the anonymous Kaggle API against the package.")
    return True


def verify(package, archive):
    expected = {p.name for p in package.iterdir() if p.is_file() and p.name != "dataset-metadata.json"}
    try:
        with ZipFile(archive) as z:
            names = [n for n in z.namelist() if not n.endswith("/")]
            if len(names) != len(set(names)) or set(names) != expected:
                raise ValueError(f"Unexpected public ZIP files: {sorted(set(names) ^ expected)}")
            for name in expected:
                if z.read(name) != (package / name).read_bytes():
                    raise ValueError(f"Published bytes differ: {name}")
    except (BadZipFile, OSError, ValueError) as exc:
        print(f"Public dataset not yet verified: {exc}")
        return False
    print(f"Verified {len(expected)} public files against the prepared package.")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("archive", type=Path, nargs="?")
    parser.add_argument("--public-files", action="store_true", help="Verify each publicly accessible file individually.")
    args = parser.parse_args()
    if args.public_files:
        ok = verify_public_files(args.package)
    elif args.archive:
        ok = verify(args.package, args.archive)
    else:
        parser.error("Specify an archive or --public-files.")
    raise SystemExit(0 if ok else 1)

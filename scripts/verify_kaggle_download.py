"""Verify an anonymous Kaggle ZIP matches the exact expected public files."""
import argparse
from pathlib import Path
from zipfile import ZipFile, BadZipFile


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
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    raise SystemExit(0 if verify(args.package, args.archive) else 1)

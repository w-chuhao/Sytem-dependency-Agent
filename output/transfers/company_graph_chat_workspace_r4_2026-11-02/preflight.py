"""Read-only checks for the HTML saved-chat chooser replacement."""

import argparse
import hashlib
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def rows(path):
    return [line.split("  ", 1) for line in path.read_text().splitlines() if line]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--installed", action="store_true")
    args = parser.parse_args()
    package = Path(__file__).resolve().parent
    errors = []
    for expected, name in rows(package / "SHA256SUMS.txt"):
        source = package / name
        if not source.is_file() or digest(source) != expected:
            errors.append(f"Transfer integrity mismatch: {name}")
    manifest = "SHA256SUMS.txt" if args.installed else "BASELINE_SHA256SUMS.txt"
    for expected, name in rows(package / manifest):
        target = args.target / name
        if not target.is_file() or digest(target) not in expected.split("|"):
            errors.append(f"Compare/merge required: {name}")
    index = args.target / "frontend/src/styles/index.css"
    if not index.is_file() or "graph-workspace.css" not in index.read_text(encoding="utf-8"):
        errors.append("Missing workspace stylesheet import prerequisite")
    for error in errors:
        print(error)
    print("PASS" if not errors else "STOP: review differences before copying/rebuilding.")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())

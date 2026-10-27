"""Read-only integrity and file-scope checks for the handover/example package."""

import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import sys


PACKAGE = Path(__file__).resolve().parent


def relative_path(value):
    path = PurePosixPath(value)
    if not value or path.is_absolute() or ".." in path.parts or "\\" in value or ":" in value:
        raise ValueError("Unsafe package-relative path")
    return path


def check_package(target=None):
    expected = {}
    for line in (PACKAGE / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        relative_path(name)
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or name in expected:
            raise ValueError("Invalid or duplicate manifest entry")
        expected[name] = digest
    actual = {p.relative_to(PACKAGE).as_posix() for p in PACKAGE.rglob("*") if p.is_file()}
    if actual != set(expected) | {"SHA256SUMS.txt"}:
        raise ValueError("Package file inventory differs from manifest")
    for name, digest in expected.items():
        path = PACKAGE / name
        if path.is_symlink() or not path.resolve().is_relative_to(PACKAGE):
            raise ValueError("Package contains an unsafe file path")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Checksum mismatch: " + name)
        if path.suffix.lower() == ".json" or path.name in {".env", "postgres.env", "runtime.env"}:
            raise ValueError("Disallowed transport filename: " + name)
        if path.suffix.lower() in {".pem", ".crt", ".key", ".cer"}:
            raise ValueError("Certificate/key artifacts must not be packaged")

    listed = (PACKAGE / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines()
    deployable = {p.relative_to(PACKAGE / "COPY_TO_REPO").as_posix()
                  for p in (PACKAGE / "COPY_TO_REPO").rglob("*") if p.is_file()}
    if len(listed) != len(set(listed)) or set(listed) != deployable:
        raise ValueError("FILES_TO_COPY.txt does not exactly match COPY_TO_REPO")
    for name in listed:
        relative_path(name)
        if not (name == "AGENTS.md" or name.startswith("handover/") or name.endswith(".env.example")):
            raise ValueError("Unexpected deployment scope: " + name)
        if not (name.endswith(".md") or name.endswith(".env.example")):
            raise ValueError("Only documentation and environment examples may be copied")
    if target is not None:
        target = target.resolve(strict=True)
        if not (target / "backend/app").is_dir() or not (target / "frontend").is_dir():
            raise ValueError("Target must be the verified existing company repository root")
        for name in listed:
            if not (target / name).resolve().is_relative_to(target):
                raise ValueError("Target path escapes repository; inspect symlinks: " + name)
    print(f"PASS: {len(expected)} file hashes, {len(listed)} requested copy paths; no live configuration read or written")
    print("Documentation/examples only. Compare target edits; fill private settings separately; no rebuild required.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, help="Optional existing company checkout; checked read-only")
    args = parser.parse_args()
    try:
        check_package(args.target)
    except (OSError, ValueError) as error:
        print("STOP:", error, file=sys.stderr)
        sys.exit(1)

"""Read-only package/source/provider checks; never opens private env files."""

import argparse
import hashlib
from pathlib import Path
import re


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--installed", action="store_true")
    args = parser.parse_args()
    package = Path(__file__).resolve().parent
    target = args.target.resolve(strict=True)
    for line in (package / "SHA256SUMS.txt").read_text().splitlines():
        expected, relative = line.split("  ", 1)
        if digest(package / relative) != expected:
            raise ValueError(f"Package checksum mismatch: {relative}")
    relative = "backend/app/repositories/postgres_session_repository.py"
    current = target / relative
    baseline = (package / "BASELINE_SHA256SUMS.txt").read_text().split()[0]
    allowed = {digest(package / relative)}
    if not args.installed:
        allowed.add(baseline)
    if digest(current) not in allowed:
        raise ValueError(f"Live source differs; compare/merge manually: {relative}")
    for relative in ("backend/app/core/postgres.py", "backend/app/services/memory/coordinator.py", "compose.yaml"):
        if not (target / relative).is_file():
            raise ValueError(f"Missing company prerequisite: {relative}")
    forbidden = re.compile(r"GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai")
    sources = list((target / "backend/app").rglob("*.py"))
    sources += list((target / "backend").glob("requirements*.txt"))
    matches = [str(path.relative_to(target)) for path in sources if forbidden.search(path.read_text(encoding="utf-8"))]
    if matches:
        raise ValueError("Reconcile unsupported active provider references before rebuilding: " + ", ".join(matches))
    print("PASS: package integrity, repository source and company provider boundary. No database/model calls made.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))

"""Read-only integrity, baseline and prerequisite checks for chat continuity R3."""

import argparse
import ast
import hashlib
from pathlib import Path
import re


def digest(path):
    # Compare source independent of Windows/Linux checkout line endings.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def manifest(path):
    return [line.split("  ", 1) for line in path.read_text().splitlines() if line]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--installed", action="store_true")
    args = parser.parse_args()
    staged = Path(__file__).resolve().parent
    errors = []
    for expected, name in manifest(staged / "SHA256SUMS.txt"):
        source = staged / name
        if not source.is_file() or digest(source) != expected:
            errors.append(f"Transfer integrity mismatch: {name}")
        elif source.suffix == ".py":
            ast.parse(source.read_text(encoding="utf-8"), filename=name)
    compare = "SHA256SUMS.txt" if args.installed else "BASELINE_SHA256SUMS.txt"
    for expected, name in manifest(staged / compare):
        target = args.target / name
        if "NEW" in expected.split("|") and not target.exists():
            continue
        if not target.is_file() or digest(target) not in expected.split("|"):
            errors.append(f"Compare/merge required: {name}")
    for expected, name in manifest(staged / "PREREQUISITE_SHA256SUMS.txt"):
        target = args.target / name
        if not target.is_file() or digest(target) not in expected.split("|"):
            errors.append(f"R1 prerequisite requires comparison/merge: {name}")
    policy = args.target / "backend/app/services/graph_chat/intent_routing.py"
    if not policy.is_file() or "def has_read_only_information_request(" not in policy.read_text(encoding="utf-8"):
        errors.append("Missing AI-agent R5 routing policy prerequisite; merge the existing R5 baseline first.")
    forbidden = re.compile(r"GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai")
    app = args.target / "backend/app"
    for path in app.rglob("*.py"):
        if forbidden.search(path.read_text(encoding="utf-8")):
            errors.append(f"Company provider boundary requires review: {path.relative_to(args.target)}")
    for error in errors:
        print(error)
    print("PASS" if not errors else "STOP: review reported differences before copying or rebuilding.")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())

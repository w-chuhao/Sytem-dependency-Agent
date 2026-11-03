"""Read-only package integrity and company evidence-UI contract checks."""
import argparse
import hashlib
from pathlib import Path
import re
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target_repo", type=Path)
    parser.add_argument("--installed", action="store_true")
    args = parser.parse_args()
    package = Path(__file__).resolve().parent
    target = args.target_repo.resolve()
    failures = []
    manifest = package / "SHA256SUMS.txt"
    if not manifest.is_file():
        raise SystemExit("Missing SHA256SUMS.txt")
    for line in manifest.read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        source = package / relative
        if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            failures.append(f"Package hash mismatch: {relative}")
    production = (package / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines()
    for relative in production:
        if not relative.startswith("frontend/src/") or ".." in Path(relative).parts:
            failures.append(f"Unexpected production path: {relative}")
        if args.installed:
            deployed = target / relative
            if not deployed.is_file() or deployed.read_bytes() != (package / relative).read_bytes():
                failures.append(f"Installed file differs: {relative}")
    contracts = {
        "frontend/src/api/evidenceApi.ts": ["generateEvidenceMemoryDraft(sourceIds: string[])", "JSON.stringify({ sourceIds })", "sourceIds: string[]"],
        "frontend/src/hooks/useEvidenceImport.ts": ["sourceIds", "generateEvidenceMemoryDraft", "ingestionStatus", "summaryStatus"],
    }
    for relative, markers in contracts.items():
        source = target / relative
        if not source.is_file():
            failures.append(f"Missing prerequisite: {relative}")
            continue
        contents = source.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in contents:
                failures.append(f"Missing prerequisite contract in {relative}: {marker}")
    forbidden = re.compile(r"GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai")
    backend = target / "backend"
    app = backend / "app"
    if not app.is_dir():
        failures.append("Missing target backend/app for provider-neutral source scan")
    source_paths = list(app.rglob("*.py")) if app.is_dir() else []
    source_paths += list(backend.glob("*requirements*.txt")) + list(backend.glob("pyproject.toml"))
    for source in source_paths:
        if any(part in {"__pycache__", "migrations", "tests"} for part in source.relative_to(backend).parts):
            continue
        for number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
            if forbidden.search(line):
                failures.append(f"Prohibited provider reference: {source.relative_to(target)}:{number}")
    if failures:
        print("Preflight failed:")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS: package hashes, multi-source frontend prerequisites, provider-neutral source scan" + (", installed production bytes" if args.installed else ""))
    print("Compare live edits and verify prerequisite backend behavior before deployment.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

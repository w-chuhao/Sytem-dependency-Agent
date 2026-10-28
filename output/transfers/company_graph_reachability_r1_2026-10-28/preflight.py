"""Read-only transfer checks; no database calls or private env reads."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def digest(path, *, normalized=False):
    value = path.read_bytes()
    if normalized:
        value = value.replace(b"\r\n", b"\n")
    return hashlib.sha256(value).hexdigest()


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
            raise ValueError("Package checksum mismatch: " + relative)
    baselines = json.loads((package / "BASELINE.txt").read_text())
    for relative, baseline in baselines.items():
        current = target / relative
        if not current.is_file():
            if baseline is None and not args.installed:
                continue
            raise ValueError("Missing production path: " + relative)
        allowed = {digest(package / relative, normalized=True)}
        if not args.installed and baseline is not None:
            allowed.add(baseline)
        if digest(current, normalized=True) not in allowed:
            raise ValueError("Live source differs; compare/merge manually: " + relative)
    if not (target / "backend/app/core/neo4j.py").is_file():
        raise ValueError("Missing existing company Neo4j driver helper")
    forbidden = re.compile(r"GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai")
    sources = list((target / "backend/app").rglob("*.py"))
    sources += list((target / "backend").glob("requirements*.txt"))
    matches = [str(path.relative_to(target)) for path in sources
               if forbidden.search(path.read_text(encoding="utf-8"))]
    if matches:
        raise ValueError("Reconcile unsupported company provider references before rebuilding: " + ", ".join(matches))
    print("PASS: transfer integrity, source baselines and company provider boundaries. No deployment performed.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))

"""Read-only integrity and baseline checks for the R24 company hotfix."""

import argparse
import hashlib
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=Path, required=True)
    args = parser.parse_args()
    package = Path(__file__).resolve().parent
    target = args.target.resolve()
    paths = (package / "FILES_TO_COPY.txt").read_text(encoding="utf-8-sig").splitlines()
    assert paths == ["backend/app/services/evidence/__init__.py", "compose.yaml"]
    hashes = dict(line.split("  ", 1) for line in
                  (package / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines())
    for path in paths:
        source = package / path
        assert source.is_file(), path
        assert hashlib.sha256(source.read_bytes()).hexdigest() == hashes[path], path
    assert (target / "backend/app/services/memory/long_term/search_projection.py").is_file(), "Apply R23 first."
    assert (target / "backend/app/services/evidence/__init__.py").is_file()
    compose = (target / "compose.yaml").read_text(encoding="utf-8")
    assert "memory-worker:" in compose and "OPENSEARCH_CA_CERT" in compose, "Expected R22 Compose baseline."
    source = (package / paths[0]).read_text(encoding="utf-8")
    for forbidden in ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai"):
        assert forbidden not in source, forbidden
    print("PASS: R24 package hashes and R22/R23 target markers verified; compare live file diffs before copying.")


if __name__ == "__main__":
    main()

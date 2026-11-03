"""Read-only integrity and prerequisite check for the R16 evaluator transfer."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FILES = (
    "backend/app/evaluation_test/evidence_rag/__init__.py",
    "backend/app/evaluation_test/evidence_rag/cases.py",
    "backend/app/evaluation_test/evidence_rag/runner.py",
    "backend/tests/test_evidence_rag_evaluation.py",
)
MANIFEST_FILES = (*FILES, "FILES_TO_COPY.txt", "README.md", "preflight.py")
BANNED = ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai", "langchain-google-genai")


def fail(message: str) -> None:
    raise SystemExit(f"PRECHECK FAILED: {message}")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: python preflight.py /path/to/company/repository")
    expected = set(MANIFEST_FILES) | {"MANIFEST.sha256"}
    actual = {path.relative_to(ROOT).as_posix() for path in ROOT.rglob("*") if path.is_file()}
    if actual != expected:
        fail(f"package file mismatch: missing={sorted(expected - actual)}, extra={sorted(actual - expected)}")
    if (ROOT / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines() != list(FILES):
        fail("FILES_TO_COPY.txt does not match the four evaluator files")
    manifest = {}
    for line in (ROOT / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        manifest[name] = digest
    if set(manifest) != set(MANIFEST_FILES):
        fail("manifest file list does not match the package")
    for name in MANIFEST_FILES:
        if sha256(ROOT / name) != manifest[name]:
            fail(f"SHA-256 mismatch: {name}")
    for name in FILES:
        source = (ROOT / name).read_text(encoding="utf-8")
        if any(token in source for token in BANNED):
            fail(f"prohibited provider reference in {name}")
        compile(source, name, "exec")
    runner = (ROOT / FILES[2]).read_text(encoding="utf-8")
    cases = (ROOT / FILES[1]).read_text(encoding="utf-8")
    for marker in ('"retrievedRank1"', '"retrievedTopK"', '"generatedAnswer"', '"semanticScore"'):
        if marker not in runner:
            fail(f"missing compact report field: {marker}")
    if "filters=configured_filters" not in cases or "_source_ranking(expected_sources, results)" not in cases:
        fail("R15 evaluator query/filter/top-K contract is missing")

    target = Path(sys.argv[1]).resolve()
    if not target.is_dir():
        fail(f"target repository does not exist: {target}")
    prerequisites = (
        "backend/app/services/evidence/service.py",
        "backend/app/services/evidence/retrieval.py",
        "backend/app/repositories/evidence_repository.py",
    )
    if any(not (target / name).is_file() for name in prerequisites):
        fail("the target is missing an R15 evidence-service/retrieval/repository prerequisite")
    service = (target / prerequisites[0]).read_text(encoding="utf-8")
    retrieval = (target / prerequisites[1]).read_text(encoding="utf-8")
    repository = (target / prerequisites[2]).read_text(encoding="utf-8")
    if "filters: dict[str, str] | None" not in service or "filters=filters" not in service:
        fail("R15 EvidenceService filter contract was not found in the live checkout")
    if "filters=normalized_filters" not in retrieval or 'filters.get("documentType"' not in repository:
        fail("R15 retrieval/repository filter contract was not found in the live checkout")
    print("PRECHECK OK: evaluator files, SHA-256 hashes, provider boundary, and R15 prerequisites match.")
    print("Compare each live file and merge newer work before copying the listed paths.")


if __name__ == "__main__":
    main()

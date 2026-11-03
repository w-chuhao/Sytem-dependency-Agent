"""Read-only integrity, coverage and R15/R16 prerequisite checks for R17."""
from pathlib import Path
import hashlib
import sys

ROOT = Path(__file__).resolve().parent
FILES = (
    "backend/app/evaluation_test/evidence_rag/runner.py",
    "backend/app/evaluation_test/evidence_rag/diagnostics.py",
)
AUXILIARY = ("README.md", "FILES_TO_COPY.txt", "preflight.py")
BANNED = ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai", "langchain-google-genai")

def fail(message):
    raise SystemExit("PRECHECK FAILED: " + message)

def read(path):
    if not path.is_file(): fail("required file missing: " + str(path))
    return path.read_text(encoding="utf-8")

def main():
    if len(sys.argv) != 2: fail("usage: python preflight.py /path/to/company/repository")
    expected = set(FILES + AUXILIARY + ("MANIFEST.sha256",))
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()}
    if actual != expected: fail("unexpected or missing archive members")
    if read(ROOT / "FILES_TO_COPY.txt").splitlines() != list(FILES): fail("copy list mismatch")
    manifest = dict((name, digest) for digest, name in (line.split("  ", 1) for line in read(ROOT / "MANIFEST.sha256").splitlines()))
    if set(manifest) != set(FILES + AUXILIARY): fail("manifest membership mismatch")
    for name, digest in manifest.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest: fail("hash mismatch: " + name)
    for name in FILES:
        source = read(ROOT / name)
        if any(token in source for token in BANNED): fail("provider-specific reference: " + name)
        compile(source, name, "exec")
    namespace = {}
    exec(compile(read(ROOT / FILES[1]), FILES[1], "exec"), namespace)
    coverage = namespace["answer_coverage"]
    assert coverage("Context. DRAIN  traffic. More notes.", ["drain traffic"])["answerCoverage"] == "full"
    assert coverage("Drain traffic.", ["drain traffic", "30 seconds"])["answerCoverage"] == "partial"
    assert coverage("Noise", ["30 seconds"])["answerCoverage"] == "none"
    assert coverage("Noise", [])["answerCoverage"] == "unlabelled"
    target = Path(sys.argv[1]).resolve()
    if not target.is_dir(): fail("target repository does not exist")
    requirements = {
        "backend/app/evaluation_test/evidence_rag/cases.py": ("summarize_retrieval_metrics", "filters=configured_filters", "_source_ranking(expected_sources, results)", '"answerSpanDiagnostics"', '"retrievedEvidence"'),
        "backend/app/evaluation_test/evidence_rag/runner.py": ("def compact_result", "def format_console_report", '"retrievedTopK"'),
        "backend/app/services/evidence/service.py": ("filters: dict[str, str] | None", "filters=filters"),
        "backend/app/services/evidence/retrieval.py": ("filters=normalized_filters",),
        "backend/app/repositories/evidence_repository.py": ('filters.get("documentType"',),
    }
    for name, markers in requirements.items():
        source = read(target / name)
        if any(marker not in source for marker in markers): fail("R15/R16 prerequisite missing: " + name)
    app = target / "backend/app"
    scan = list(app.rglob("*.py"))
    scan += [p for p in (target / "backend/requirements.txt", target / "backend/.env.example") if p.is_file()]
    for path in scan:
        if any(token in read(path) for token in BANNED): fail("resolve active provider reference before rebuilding: " + str(path.relative_to(target)))
    print("PRECHECK OK: package hashes, syntax, coverage smoke checks, R15/R16 contracts and provider boundary.")
    print("Compare and merge live edits before copying. This does not prove deployment or gateway behavior.")

if __name__ == "__main__":
    main()

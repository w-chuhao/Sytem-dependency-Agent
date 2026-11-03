"""Read-only R18 integrity, scoring and company prerequisite checks (stdlib only)."""

from pathlib import Path
import hashlib
import sys


ROOT = Path(__file__).resolve().parent
FILES = (
    "backend/app/evaluation_test/evidence_rag/cases.py",
    "backend/app/evaluation_test/evidence_rag/metrics.py",
    "backend/app/evaluation_test/evidence_rag/runner.py",
)
AUXILIARY = ("README.md", "FILES_TO_COPY.txt", "preflight.py")
BANNED = ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai", "langchain-google-genai")


def fail(message):
    raise SystemExit("PRECHECK FAILED: " + message)


def read(path):
    if not path.is_file():
        fail("required file missing: " + str(path))
    return path.read_text(encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        fail("usage: python preflight.py /path/to/company/repository")
    expected = set(FILES + AUXILIARY + ("MANIFEST.sha256",))
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()}
    if actual != expected:
        fail("unexpected or missing transfer files")
    if read(ROOT / "FILES_TO_COPY.txt").splitlines() != list(FILES):
        fail("copy manifest mismatch")
    manifest = dict((name, digest) for digest, name in
                    (line.split("  ", 1) for line in read(ROOT / "MANIFEST.sha256").splitlines()))
    if set(manifest) != set(FILES + AUXILIARY):
        fail("hash manifest membership mismatch")
    for name, digest in manifest.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            fail("hash mismatch: " + name)
    for name in FILES:
        source = read(ROOT / name)
        if any(token in source for token in BANNED):
            fail("provider-specific reference: " + name)
        compile(source, name, "exec")

    namespace = {}
    exec(compile(read(ROOT / FILES[1]), FILES[1], "exec"), namespace)
    case = {"expectedOutcome": "answer", "expectedAnswerSpans": ["30 seconds", "jitter"],
            "relevanceJudgments": [{"sourceId": "s", "chunkId": "c", "relevant": True}]}
    evidence = [{"sourceId": "s", "chunkId": "c", "text": "Wait 30 seconds. Add jitter."}]
    namespace["validate_relevance_judgments"](case)
    metric = namespace["evaluate_metrics"](case, evidence, {"status": "ok", "answer": "Wait 30 seconds."}, 5)
    if metric["precisionAtK"]["score"] != 0.2 or metric["retrievedPhraseCoverageAtK"]["score"] != 1:
        fail("precision/coverage smoke check")
    if metric["generatedAnswerPhraseCoverage"]["score"] != 0.5:
        fail("generated coverage smoke check")
    case.pop("relevanceJudgments")
    if namespace["evaluate_metrics"](case, evidence, {"status": "ok", "answer": ""}, 5)["precisionAtK"]["score"] is not None:
        fail("unlabelled precision must remain unavailable")

    target = Path(sys.argv[1]).resolve()
    if not target.is_dir():
        fail("target checkout missing")
    prerequisites = {
        "backend/app/evaluation_test/evidence_rag/__init__.py": ("summarize_retrieval_metrics",),
        "backend/app/evaluation_test/evidence_rag/cases.py": ("filters=configured_filters", "_source_ranking(expected_sources, results)"),
        "backend/app/evaluation_test/evidence_rag/runner.py": ("firstFullAnswerRank", "generatedAnswerCoverage"),
        "backend/app/evaluation_test/evidence_rag/diagnostics.py": ("def answer_coverage", "missingAnswerSpans"),
        "backend/app/services/evidence/service.py": ("filters=filters",),
        "backend/app/services/evidence/retrieval.py": ("filters=normalized_filters",),
        "backend/app/repositories/evidence_repository.py": ('filters.get("documentType"',),
    }
    for name, markers in prerequisites.items():
        if any(marker not in read(target / name) for marker in markers):
            fail("missing R15-R17 contract: " + name)
    scan = list((target / "backend/app").rglob("*.py"))
    scan += [p for p in (target / "backend/requirements.txt", target / "backend/.env.example") if p.is_file()]
    for path in scan:
        if any(token in read(path) for token in BANNED):
            fail("resolve active provider reference before rebuild: " + str(path.relative_to(target)))
    print("PRECHECK OK: hashes, syntax, metric smoke checks, R15-R17 contracts and provider boundary.")
    print("Compare live edits before copying. This is not proof of deployment or live accuracy.")


if __name__ == "__main__":
    main()

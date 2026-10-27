"""Read-only R19 integrity, metric smoke and company-contract checks (stdlib)."""

import hashlib
import importlib
from pathlib import Path
import sys
from types import ModuleType

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
FILES = tuple("backend/app/evaluation_test/evidence_rag/" + name for name in (
    "__init__.py", "cases.py", "diagnostics.py", "metrics.py", "runner.py",
))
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
    actual = {path.relative_to(ROOT).as_posix() for path in ROOT.rglob("*") if path.is_file()}
    if actual != set(FILES + AUXILIARY + ("MANIFEST.sha256",)):
        fail("unexpected or missing transfer files")
    if read(ROOT / "FILES_TO_COPY.txt").splitlines() != list(FILES):
        fail("copy manifest mismatch")
    entries = [line.split("  ", 1) for line in read(ROOT / "MANIFEST.sha256").splitlines()]
    if len(entries) != len(FILES + AUXILIARY) or {name for _, name in entries} != set(FILES + AUXILIARY):
        fail("hash manifest membership mismatch")
    for digest, name in entries:
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            fail("hash mismatch: " + name)
    for name in FILES:
        source = read(ROOT / name)
        if any(token in source for token in BANNED):
            fail("provider-specific reference: " + name)
        compile(source, name, "exec")
    package = ModuleType("r19_preflight")
    package.__path__ = [str(ROOT / "backend/app/evaluation_test/evidence_rag")]
    sys.modules[package.__name__] = package
    cases = importlib.import_module("r19_preflight.cases")
    query_case = {
        "caseId": "smoke", "question": "Who owns ABC?", "expectedOutcome": "answer",
        "systemIds": [], "filters": {}, "conversationHistory": [],
        "expectedSourceIds": ["s"], "expectedChunkIds": [], "expectedCitations": [],
        "expectedAnswerSpans": ["John"],
        "relevanceJudgments": [
            {"sourceId": "s", "chunkId": "c1", "relevant": False},
            {"sourceId": "s", "chunkId": "c2", "relevant": True},
        ],
    }

    class Retrieval:
        calls = 0

        def search(self, **kwargs):
            self.calls += 1
            return [
                {"sourceId": "s", "chunkId": "c1", "text": "System Owner ABC"},
                {"sourceId": "s", "chunkId": "c2", "text": "System Owner John"},
            ]

    service = Retrieval()
    result = cases.evaluate_case(service, query_case, scope_id="smoke")
    metrics = result["metrics"]["byK"]
    if service.calls != 1 or len(result["retrievedTopK"]) != 2:
        fail("single search / all ranks check")
    if metrics["1"]["literalPhraseCoverage"] != 0 or metrics["5"]["literalPhraseCoverage"] != 1:
        fail("literal phrase coverage check")
    if metrics["5"]["precision"] != 0.2 or metrics["5"]["passageReciprocalRank"] != 0.5:
        fail("reviewed passage metrics check")
    query_case.pop("relevanceJudgments")
    if cases.evaluate_case(service, query_case, scope_id="smoke")["metrics"]["byK"]["5"]["precision"] is not None:
        fail("missing labels must stay unscored")
    target = Path(sys.argv[1]).resolve()
    if not target.is_dir():
        fail("target checkout missing")
    prerequisites = {
        "backend/app/services/evidence/retrieval.py": (
            "class EvidenceRetrievalService", "filters=normalized_filters", "embedding_dimensions",
        ),
        "backend/app/repositories/evidence_repository.py": ("def search_hybrid_chunks", 'filters.get("documentType"'),
        "backend/app/services/ai_model/__init__.py": ("AIEmbeddingClient",),
        "backend/app/core/config.py": ("ai_embedding_dimensions", "evidence_retrieval_default_limit"),
    }
    for name, markers in prerequisites.items():
        if any(marker not in read(target / name) for marker in markers):
            fail("missing retrieval/config prerequisite: " + name)
    for name in FILES:
        read(target / name)
    scan = list((target / "backend/app").rglob("*.py"))
    scan += [path for path in (target / "backend/requirements.txt", target / "backend/.env.example") if path.is_file()]
    for path in scan:
        if any(token in read(path) for token in BANNED):
            fail("resolve active provider reference before rebuild: " + str(path.relative_to(target)))
    print("PRECHECK OK: hashes, syntax, retrieval-only smoke, retrieval/config contracts, provider boundary.")
    print("Compare live edits and prerequisite revisions before copying. This does not prove deployment.")


if __name__ == "__main__":
    main()

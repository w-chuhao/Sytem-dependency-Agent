"""Read-only integrity and prerequisite check for the company R20 transfer."""

import argparse
import ast
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FORBIDDEN = ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai", "langchain-google-genai")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, help="Existing company checkout; read only")
    args = parser.parse_args()
    errors = []
    files = (ROOT / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines()
    expected = {}
    for line in (ROOT / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        expected[name] = digest
    for name, digest in expected.items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            errors.append(f"Missing or unsafe transfer path: {name}")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            errors.append(f"Hash mismatch: {name}")
    for name in files:
        path = ROOT / name
        if name not in expected or not name.startswith(("backend/app/", "backend/migrations/")):
            errors.append(f"Unexpected production path: {name}")
            continue
        if name.endswith(".py"):
            ast.parse(path.read_text(encoding="utf-8"), filename=name)
        elif not name.endswith(".sql"):
            errors.append(f"Unexpected file type: {name}")
        if any(token in path.read_text(encoding="utf-8") for token in FORBIDDEN):
            errors.append(f"Provider-specific code in transfer: {name}")
    if args.target:
        target = args.target.resolve()
        prerequisites = {
            "backend/app/services/evidence/service.py": ("def draft_memory(self, source_ids", "def _process_job"),
            "backend/app/repositories/evidence_repository.py": ("def passage_context", "def read_operational_data"),
            "backend/app/services/evidence/context.py": ("class EvidenceContextService",),
            "backend/app/services/ai_agent/tools/evidence_search.py": ("getEvidenceContext",),
            "backend/app/core/config.py": ("docling_python_version", "AI_MODEL_BASE_URL"),
            "backend/app/evaluation_test/evidence_rag/runner.py": ("reportVersion",),
        }
        for name, markers in prerequisites.items():
            path = target / name
            content = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
            if any(marker not in content for marker in markers):
                errors.append(f"Missing prerequisite or incompatible live file: {name}")
        for path in (target / "backend/app").rglob("*.py"):
            if any(token in path.read_text(encoding="utf-8-sig") for token in FORBIDDEN):
                errors.append(f"Provider-specific active code: {path}")
        identical = sum((target / name).is_file() and (target / name).read_bytes() == (ROOT / name).read_bytes() for name in files)
        print(f"Target already matches {identical}/{len(files)} production files. Review every other diff before copying.")
    if errors:
        for error in errors:
            print("ERROR:", error)
        raise SystemExit(1)
    print(f"PASS: {len(files)} production paths, hashes, Python syntax, and provider boundary checked.")
    print("This does not prove live database, OpenSearch, model, or deployment behavior.")


if __name__ == "__main__":
    main()

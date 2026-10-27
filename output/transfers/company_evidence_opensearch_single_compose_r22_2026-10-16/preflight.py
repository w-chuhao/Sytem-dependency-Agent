"""Read-only integrity and company-baseline checks for evidence R22."""

import argparse
import ast
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BASELINE_COMPOSE_SHA256 = "0e519f2dedf0991de97ff5b2b395db92fc18cca6a2f706a8b2e0099586ad171a"
FORBIDDEN = ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai", "langchain-google-genai")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, help="Existing company checkout; read only")
    args = parser.parse_args()
    errors: list[str] = []
    files = (ROOT / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines()
    expected = {}
    for line in (ROOT / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        checksum, name = line.split("  ", 1)
        expected[name] = checksum
    if len(files) != len(set(files)) or len(files) != 13:
        errors.append("Expected 13 distinct production paths.")
    if any(name.endswith(".json") for name in expected):
        errors.append("JSON member in transfer manifest.")
    for name, checksum in expected.items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file() or digest(path) != checksum:
            errors.append(f"Missing, unsafe or changed package file: {name}")
    for name in files:
        if name not in expected or not name.startswith(("backend/app/", "backend/migrations/", "scripts/company/", "compose.yaml")):
            errors.append(f"Unexpected or unhashed production path: {name}")
            continue
        path = ROOT / name
        if name.endswith(".py"):
            try:
                ast.parse(path.read_text(encoding="utf-8"), filename=name)
            except SyntaxError as exc:
                errors.append(f"Python syntax error: {name}: {exc}")
        if name.startswith("backend/app/") and any(token in path.read_text(encoding="utf-8") for token in FORBIDDEN):
            errors.append(f"Provider-specific active code: {name}")
    compose = (ROOT / "compose.yaml").read_text(encoding="utf-8")
    for marker in ("opensearchproject/opensearch:3.6.0", "OPENSEARCH_INITIAL_ADMIN_PASSWORD", "cs-innovation_opensearch-data", "OPENSEARCH_CA_CERT", "evidence-worker:", "memory-worker:"):
        if marker not in compose:
            errors.append(f"Missing Compose contract: {marker}")
    if "EVIDENCE_SEARCH_BACKEND:" in compose:
        errors.append("Compose must leave retrieval selection to backend/.env.")
    if any(marker in compose for marker in ("DISABLE_SECURITY_PLUGIN=true", "ssl_verify=False", "verify_certs=False")):
        errors.append("Security or TLS bypass found in Compose.")
    if args.target:
        target = args.target.resolve()
        if not (target / "backend/app").is_dir():
            errors.append("Target is not an existing company checkout.")
        baseline = target / "compose.yaml"
        existing = baseline.read_text(encoding="utf-8-sig") if baseline.is_file() else ""
        existing_hash = hashlib.sha256(existing.replace("\r\n", "\n").encode("utf-8")).hexdigest()
        if existing_hash not in (BASELINE_COMPOSE_SHA256, digest(ROOT / "compose.yaml")):
            errors.append("Live compose.yaml differs from the reviewed company baseline: merge R22 additions manually.")
        prerequisites = {
            "backend/app/services/evidence/service.py": ("def draft_memory(self, source_ids", "def _process_job"),
            "backend/app/repositories/evidence_repository.py": ("def passage_context", "def read_operational_data"),
            "backend/app/services/ai_agent/tools/evidence_search.py": ("getEvidenceContext",),
            "backend/app/core/config.py": ("docling_python_version", "AI_MODEL_BASE_URL"),
            "backend/app/evaluation_test/evidence_rag/runner.py": ("reportVersion",),
        }
        for name, markers in prerequisites.items():
            path = target / name
            content = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
            if any(marker not in content for marker in markers):
                errors.append(f"Missing R6/evidence/Docling prerequisite or incompatible live file: {name}")
        for path in (target / "backend/app").rglob("*.py"):
            if any(token in path.read_text(encoding="utf-8-sig") for token in FORBIDDEN):
                errors.append(f"Provider-specific active code: {path}")
        identical = sum((target / name).is_file() and (target / name).read_bytes() == (ROOT / name).read_bytes() for name in files)
        print(f"Target already matches {identical}/{len(files)} production files; inspect every remaining diff.")
    if errors:
        for error in errors:
            print("ERROR:", error)
        raise SystemExit(1)
    print(f"PASS: {len(files)} production paths, hashes, Python syntax, provider boundary and Compose markers.")
    print("This does not prove Nexus pull, live database, OpenSearch startup, model behavior or retrieval quality.")


if __name__ == "__main__":
    main()

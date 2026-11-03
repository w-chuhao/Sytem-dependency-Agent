"""Read-only package and R29 company baseline checks; standard library only."""

import argparse
import ast
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FORBIDDEN = ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai", "langchain-google-genai")
EXPECTED = {
    "backend/app/rag_refresh.py", "backend/app/repositories/evidence_refresh_repository.py",
    *("backend/app/services/evidence/refresh/" + name for name in
      ("__init__.py", "cli.py", "policy.py", "preparation.py", "projection.py", "service.py")),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_package():
    listed = (ROOT / "FILES_TO_COPY.txt").read_text().splitlines()
    if len(listed) != 8 or set(listed) != EXPECTED:
        raise ValueError("Expected exactly eight R30 production paths.")
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt"}
    manifest = {}
    for line in (ROOT / "SHA256SUMS.txt").read_text().splitlines():
        checksum, relative = line.split("  ", 1)
        if relative in manifest or relative not in actual or digest(ROOT / relative) != checksum:
            raise ValueError(f"Integrity mismatch: {relative}")
        manifest[relative] = checksum
    if set(manifest) != actual:
        raise ValueError("Unmanifested or missing package file.")
    for name in actual:
        if name.endswith(".json") or "__pycache__" in name or name.startswith("backend/tests/"):
            raise ValueError(f"Excluded artifact: {name}")
        if name.startswith("backend/") and name not in EXPECTED:
            raise ValueError(f"Unexpected production path: {name}")
        if name.endswith(".py"):
            source = (ROOT / name).read_text(encoding="utf-8-sig")
            ast.parse(source, filename=name)
            if name in EXPECTED and any(token in source for token in FORBIDDEN):
                raise ValueError(f"Company provider restriction violated: {name}")
    print("PASS: package integrity, eight-file scope, Python syntax and transport exclusions.")


def check_target(target):
    prefix = "backend/app/services/evidence/"
    contracts = {
        prefix + "content_quality.py": ("class EvidenceContentQuality",),
        prefix + "conversion/normalizer.py": ("VERSION = 2", "pending_parts", "elementRef"),
        prefix + "conversion/preparation.py": ("PythonDoclingConverter", "normalizer-", "conversion_options"),
        prefix + "conversion/artifacts.py": ("selectedSectionIds", "class ConversionArtifacts"),
        prefix + "chunk_hierarchy.py": ("class EvidenceChunkHierarchy",),
        prefix + "opensearch_trial.py": ("class OpenSearchEvidenceIndex", "def ensure_index", "def index_chunks"),
        prefix + "retrieval.py": ("_search_opensearch", "EvidenceContentQuality"),
        prefix + "__init__.py": ("__getattr__",),
        "backend/app/core/config.py": ("opensearch_url", "ai_model_base_url", "docling_backend"),
        "backend/app/services/ai_model/ai_clients.py": ("class AIEmbeddingClient",),
        "backend/app/repositories/evidence_repository.py": ("evidence_chunk_parents", "parent_id"),
    }
    for relative, markers in contracts.items():
        source = (target / relative).read_text(encoding="utf-8-sig")
        if any(marker not in source for marker in markers):
            raise ValueError(f"Missing R29/R22/R24/company prerequisite: {relative}")
    for relative in EXPECTED:
        path = target / relative
        if path.exists() and digest(path) != digest(ROOT / relative):
            raise ValueError(f"R30 path already exists with different content; review/merge: {relative}")
    for path in (target / "backend/app").rglob("*.py"):
        if any(token in path.read_text(encoding="utf-8-sig") for token in FORBIDDEN):
            raise ValueError(f"Company provider restriction violated: {path.relative_to(target)}")
    requirements = target / "backend/requirements.txt"
    if any(token in requirements.read_text(encoding="utf-8-sig") for token in FORBIDDEN):
        raise ValueError("Company provider restriction violated: backend/requirements.txt")
    print("PASS: company source prerequisites. Database/schema/converter health still require the runtime dry-run/trial.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path)
    parser.add_argument("--package-only", action="store_true")
    args = parser.parse_args()
    try:
        check_package()
        if not args.package_only:
            if args.target is None:
                raise ValueError("Supply --target, or --package-only for archive verification.")
            check_target(args.target)
    except (OSError, ValueError, SyntaxError) as error:
        print(f"FAIL: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

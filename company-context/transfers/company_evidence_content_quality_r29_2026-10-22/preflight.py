"""Read-only R29 integrity and company baseline checks; Python standard library only."""

import argparse
import ast
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PREFIX = "backend/app/services/evidence/"
FILES = {PREFIX + path for path in (
    "content_quality.py", "document_processor.py", "retrieval.py",
    "conversion/normalizer.py", "conversion/preparation.py",
)}
FORBIDDEN = ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai", "langchain-google-genai")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_path(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Unsafe relative path: {relative}")
    return path


def check_package():
    listed = (ROOT / "FILES_TO_COPY.txt").read_text().splitlines()
    if len(listed) != len(FILES) or set(listed) != FILES:
        raise ValueError("Production file list differs from the five reviewed files.")
    manifest = {}
    for line in (ROOT / "SHA256SUMS.txt").read_text().splitlines():
        checksum, relative = line.split("  ", 1)
        if relative in manifest or digest(checked_path(ROOT, relative)) != checksum:
            raise ValueError(f"Integrity mismatch: {relative}")
        manifest[relative] = checksum
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt"}
    if actual != set(manifest):
        raise ValueError("Missing or unmanifested package files.")
    for relative in actual:
        if relative.endswith(".json") or "__pycache__" in Path(relative).parts or relative.startswith("backend/tests/"):
            raise ValueError(f"Excluded artifact: {relative}")
        if relative.startswith("backend/") and relative not in FILES:
            raise ValueError(f"Unexpected production file: {relative}")
        if relative.endswith(".py"):
            source = checked_path(ROOT, relative).read_text(encoding="utf-8-sig")
            ast.parse(source, filename=relative)
            if relative in FILES and any(value in source for value in FORBIDDEN):
                raise ValueError(f"Company provider restriction violated: {relative}")
    print("PASS: five production files, integrity, syntax and transport exclusions.")


def check_target(target):
    required = {
        PREFIX + "retrieval.py": ("_search_opensearch", "last_search_backend", "fusion_score", "active_chunks_by_ids"),
        PREFIX + "conversion/preparation.py": ("PythonDoclingConverter", "options_hash", "conversion_options", "backend"),
        PREFIX + "conversion/normalizer.py": ("class DoclingNormalizer", "_table_rows"),
        PREFIX + "conversion/artifacts.py": ("class ConversionArtifacts", "selectedSectionIds"),
        PREFIX + "conversion/local.py": ("class PythonDoclingConverter",),
        PREFIX + "opensearch_trial.py": ("class OpenSearchEvidenceIndex",),
        PREFIX + "__init__.py": ("__getattr__",),
        "backend/app/core/config.py": ("opensearch_url", "evidence_search_backend", "docling_backend", "ai_embedding_dimensions"),
    }
    for relative, markers in required.items():
        path = checked_path(target, relative)
        source = path.read_text(encoding="utf-8-sig")
        if any(marker not in source for marker in markers):
            raise ValueError(f"Missing R22/R23/R24 or Docling R9 prerequisite: {relative}")
    for path in (target / "backend/app").rglob("*.py"):
        if any(value in path.read_text(encoding="utf-8-sig") for value in FORBIDDEN):
            raise ValueError(f"Company provider restriction violated: {path.relative_to(target)}")
    requirements = target / "backend/requirements.txt"
    if any(value in requirements.read_text(encoding="utf-8-sig") for value in FORBIDDEN):
        raise ValueError("Company provider restriction violated: backend/requirements.txt")
    for line in (ROOT / "BASELINE_SHA256.txt").read_text().splitlines():
        checksum, relative = line.split("  ", 1)
        path = checked_path(target, relative)
        if checksum == "NEW":
            if path.exists() and digest(path) != digest(ROOT / relative):
                print(f"REVIEW: new path already has different content: {relative}")
        elif not path.exists():
            raise ValueError(f"Required baseline file missing: {relative}")
        elif digest(path) not in {checksum, digest(ROOT / relative)}:
            print(f"REVIEW: {relative} differs from baseline and R29; merge newer edits.")
    print("PASS: required company source contracts and provider scan. Review diffs before copying.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path)
    parser.add_argument("--package-only", action="store_true")
    args = parser.parse_args()
    try:
        check_package()
        if not args.package_only:
            if args.target is None:
                raise ValueError("Supply --target, or --package-only for transport verification.")
            check_target(args.target.resolve())
    except (OSError, ValueError, SyntaxError) as error:
        print(f"FAIL: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

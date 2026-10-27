"""Read-only R26 package integrity and live source compatibility checks (stdlib only)."""

import argparse
import ast
import hashlib
from pathlib import Path


PACKAGE = Path(__file__).resolve().parent
PREFIX = "backend/app/evaluation_test/evidence_rag/"
PRODUCTION = {PREFIX + name for name in (
    "cases.py", "diagnostics.py", "runner.py",
)}
FORBIDDEN = ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai", "langchain-google-genai")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_path(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"Unsafe package path: {relative}")
    return path


def check_package():
    listed = (PACKAGE / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines()
    if len(listed) != len(PRODUCTION) or set(listed) != PRODUCTION:
        raise ValueError("FILES_TO_COPY.txt does not match the three reviewed evaluator paths.")
    manifest = {}
    for line in (PACKAGE / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        if relative in manifest or sha256(checked_path(PACKAGE, relative)) != digest:
            raise ValueError(f"Package hash mismatch: {relative}")
        manifest[relative] = digest
    actual = {
        path.relative_to(PACKAGE).as_posix() for path in PACKAGE.rglob("*")
        if path.is_file() and path.name != "SHA256SUMS.txt"
    }
    if actual != set(manifest):
        raise ValueError("Package has missing or unmanifested files.")
    for relative in actual:
        if Path(relative).suffix.lower() == ".json" or "__pycache__" in Path(relative).parts:
            raise ValueError(f"Forbidden transport artifact: {relative}")
        if relative.startswith("backend/") and relative not in PRODUCTION:
            raise ValueError(f"Unexpected deployable file: {relative}")
        if relative.endswith(".py"):
            source = checked_path(PACKAGE, relative).read_text(encoding="utf-8")
            ast.parse(source, filename=relative)
            if relative in PRODUCTION and any(token in source for token in FORBIDDEN):
                raise ValueError(f"Company provider restriction violated: {relative}")
    print("PASS: three production files, all package hashes, Python syntax, transport exclusions.")


def check_target(target):
    target = target.resolve()
    required = {
        "backend/app/services/evidence/retrieval.py": ("_search_opensearch", "last_search_backend", "filters"),
        "backend/app/core/config.py": ("evidence_search_backend", "opensearch_url", "ai_embedding_dimensions"),
        "backend/app/services/ai_model/__init__.py": ("AIEmbeddingClient",),
        "backend/app/services/evidence/__init__.py": ("__getattr__",),
        PREFIX + "__init__.py": ("evaluate_case", "load_cases", "validate_cases"),
        PREFIX + "retrieval.py": ("create_document_retrieval_service", "last_search_backend"),
        PREFIX + "metrics.py": ("METRIC_NAMES", "answerHitAtK"),
    }
    for relative, markers in required.items():
        path = checked_path(target, relative)
        if not path.is_file():
            raise ValueError(f"Required live prerequisite is missing: {relative}")
        source = path.read_text(encoding="utf-8-sig")
        if any(marker not in source for marker in markers):
            raise ValueError(f"Missing R25 and R22/R23/R24 source contracts: {relative}; merge prerequisites first.")
        if relative.endswith("/__init__.py") and "DocumentOnlyAnswerGenerator" in source:
            raise ValueError(f"Stale pre-R19 evaluator export: {relative}")
    retrieval_source = (target / "backend/app/services/evidence/retrieval.py").read_text(encoding="utf-8")
    tree = ast.parse(retrieval_source)
    search = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "search")
    if "filters" not in {arg.arg for arg in search.args.kwonlyargs + search.args.args}:
        raise ValueError("The live retrieval search does not accept structured filters.")
    for path in (target / "backend/app").rglob("*.py"):
        if any(token in path.read_text(encoding="utf-8-sig") for token in FORBIDDEN):
            raise ValueError(f"Company provider restriction violated: {path.relative_to(target)}")
    requirements = target / "backend/requirements.txt"
    if not requirements.is_file():
        raise ValueError("Required live backend/requirements.txt is missing.")
    if any(token in requirements.read_text(encoding="utf-8-sig") for token in FORBIDDEN):
        raise ValueError("Company provider restriction violated: backend/requirements.txt")
    for line in (PACKAGE / "BASELINE_SHA256.txt").read_text(encoding="utf-8").splitlines():
        digest, relative = line.split("  ", 1)
        path = checked_path(target, relative)
        if not path.is_file():
            raise ValueError(f"Required R25 evaluator file is missing: {relative}")
        payload = checked_path(PACKAGE, relative)
        if sha256(path) not in {digest, sha256(payload)}:
            print(f"REVIEW: {relative} differs from both the reviewed R25 baseline and R26; merge newer edits.")
    print("PASS: live source prerequisites and provider scan. Review file diffs before copying.")
    print("Source checks do not prove runtime deployment, index population, or retrieval accuracy.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", type=Path)
    parser.add_argument("--package-only", action="store_true")
    args = parser.parse_args()
    try:
        check_package()
        if args.package_only:
            print("Live target checks skipped (--package-only).")
        elif args.target is None:
            raise ValueError("Supply the live checkout path, or use --package-only for archive checks.")
        else:
            check_target(args.target)
    except (OSError, ValueError, SyntaxError, StopIteration) as error:
        print(f"FAIL: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

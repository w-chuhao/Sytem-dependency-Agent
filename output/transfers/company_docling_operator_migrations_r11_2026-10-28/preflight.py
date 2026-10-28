"""Read-only integrity, prerequisite, and moved-file comparison for R11."""

import argparse
import ast
import hashlib
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
FILES = (
    "backend/migrations/clear_postgres_tables.sql",
    "backend/migrations/company_setup_migrations.py",
    "backend/migrations/migrate_simplified_graph_schema.py",
    "backend/migrations/reembed_qwen3_embedding_4b.py",
    "scripts/company/docling_runtime/setup.py",
)
MOVED = (
    ("backend/scripts/clear_postgres_tables.sql", FILES[0]),
    ("backend/scripts/migrate_simplified_graph_schema.py", FILES[2]),
    ("backend/scripts/reembed_qwen3_embedding_4b.py", FILES[3]),
)
PREREQUISITES = (
    "scripts/company/fresh-setup.sh",
    "scripts/company/docling_runtime/common.py",
    "scripts/company/docling_runtime/deploy.py",
    "backend/migrations/company_backend_memory_schema_2560.sql",
    "backend/migrations/company_frontend_evidence_schema_2560.sql",
    "backend/migrations/20261008_docling_preparation.sql",
    "infra/sql/postgres-entrypoint.sh",
)


def normalized(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def read_hashes() -> dict[str, str]:
    entries = {}
    for line in (ROOT / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, path = line.split("  ", 1)
        entries[path] = digest
    return entries


def verify_package() -> None:
    manifest = tuple((ROOT / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines())
    if manifest != FILES:
        raise ValueError("FILES_TO_COPY.txt differs from the reviewed five-file scope")
    hashes = read_hashes()
    if set(hashes) != set(FILES):
        raise ValueError("SHA256SUMS.txt differs from FILES_TO_COPY.txt")
    for path in FILES:
        source = ROOT / path
        if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != hashes[path]:
            raise ValueError(f"Missing or modified transfer file: {path}")
        if source.suffix == ".py":
            ast.parse(source.read_text(encoding="utf-8"), filename=path)
    if any(path.suffix.lower() == ".json" for path in ROOT.rglob("*")):
        raise ValueError("JSON filename found in transfer")
    # setup.py deliberately names forbidden providers in its rejection regex.
    # The other transferred Python files have no model-client responsibility.
    active = b"\n".join((ROOT / path).read_bytes() for path in FILES
                        if path.endswith(".py") and not path.endswith("/setup.py"))
    for forbidden in (b"GeminiTextClient", b"GeminiEmbeddingClient", b"GEMINI_",
                      b"google-genai", b"langchain-google-genai"):
        if forbidden in active:
            raise ValueError("Provider-specific company code found in transfer")
    print("PASS: five production paths, hashes, Python syntax and transport scope")


def inspect_target(target: Path) -> None:
    if not target.is_dir():
        raise ValueError("Target checkout does not exist")
    missing = [path for path in PREREQUISITES if not (target / path).is_file()]
    if missing:
        raise ValueError("Missing Docling R9/R10 prerequisite paths: " + ", ".join(missing))
    for old, new in MOVED:
        old_file = target / old
        if not old_file.is_file():
            print(f"OLD ABSENT: {old}")
            continue
        old_bytes = normalized(old_file.read_bytes())
        new_bytes = normalized((ROOT / new).read_bytes())
        if old.endswith("clear_postgres_tables.sql"):
            old_bytes = old_bytes.replace(old.encode(), new.encode())
        status = "matches packaged move" if old_bytes == new_bytes else "DIFFERS: review/merge before removal"
        print(f"OLD {status}: {old}")
    for new in FILES:
        current = target / new
        if current.is_file() and normalized(current.read_bytes()) != normalized((ROOT / new).read_bytes()):
            print(f"EXISTING TARGET DIFFERS: {new} (merge rather than overwrite)")
    print("PASS: prerequisite paths found; no target files changed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, help="Existing company checkout to inspect read-only")
    args = parser.parse_args()
    try:
        verify_package()
        if args.target:
            inspect_target(args.target.resolve())
    except (OSError, ValueError, SyntaxError) as error:
        print(f"STOP: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

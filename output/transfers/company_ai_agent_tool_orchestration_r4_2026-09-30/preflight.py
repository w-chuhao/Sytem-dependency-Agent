"""Read-only preflight for the R4 company chat-answer overlay."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
FILES = (
    "backend/app/services/ai_agent/constants.py",
    "backend/app/services/graph_chat/chat_service/service.py",
    "backend/app/services/shared/constants.py",
)
PACKAGE_FILES = (*FILES, "FILES_TO_COPY.txt", "README.md", "preflight.py")
BANNED = (
    "GeminiTextClient",
    "GeminiEmbeddingClient",
    "GEMINI_",
    "google-genai",
    "langchain-google-genai",
)


def fail(message: str) -> None:
    print(f"PRECHECK FAILED: {message}")
    raise SystemExit(1)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    missing = [name for name in (*PACKAGE_FILES, "MANIFEST.sha256") if not (PACKAGE_ROOT / name).is_file()]
    if missing:
        fail("transfer is missing: " + ", ".join(missing))

    copy_paths = (PACKAGE_ROOT / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines()
    if copy_paths != list(FILES):
        fail("FILES_TO_COPY.txt does not match the production file list")

    unexpected = [
        path.relative_to(PACKAGE_ROOT).as_posix()
        for path in PACKAGE_ROOT.rglob("*")
        if path.is_file() and path.relative_to(PACKAGE_ROOT).as_posix() not in {*PACKAGE_FILES, "MANIFEST.sha256"}
    ]
    if unexpected:
        fail("unexpected package files: " + ", ".join(unexpected))

    manifest = {}
    for line in (PACKAGE_ROOT / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split("  ", 1)
            manifest[name] = digest
    if set(manifest) != set(PACKAGE_FILES):
        fail("manifest file list does not match the package")
    for name in PACKAGE_FILES:
        if manifest[name] != sha256(PACKAGE_ROOT / name):
            fail(f"manifest mismatch for {name}")

    for name in FILES:
        source = (PACKAGE_ROOT / name).read_text(encoding="utf-8")
        matches = [token for token in BANNED if token in source]
        if matches:
            fail(f"{name} contains prohibited company provider references: {matches}")
        compile(source, name, "exec")

    prompts = (PACKAGE_ROOT / FILES[0]).read_text(encoding="utf-8")
    service = (PACKAGE_ROOT / FILES[1]).read_text(encoding="utf-8")
    verifier = (PACKAGE_ROOT / FILES[2]).read_text(encoding="utf-8")
    for required in ("short direct dependency list", "historical memory documents a concrete fix", "Recommended Next Steps"):
        if required not in prompts:
            fail(f"adaptive answer contract is missing: {required}")
    if 'agent_result.get("aiExplanation") is None' not in service:
        fail("explicitly empty explanations would still trigger fallback synthesis")
    if "Only detailed investigations need Impact Analysis Summary" not in verifier:
        fail("conditional verifier presentation rule is missing")

    if len(sys.argv) > 1:
        target = Path(sys.argv[1]).resolve()
        if not target.is_dir():
            fail(f"target checkout does not exist: {target}")
        prerequisites = (
            "backend/app/services/ai_agent/langgraph_workflow/workflow.py",
            "backend/app/services/ai_agent/langgraph_workflow/nodes.py",
            "backend/app/services/ai_model/ai_clients.py",
        )
        absent = [name for name in prerequisites if not (target / name).is_file()]
        if absent:
            fail("target is missing R1-R3 prerequisites: " + ", ".join(absent))
        workflow = (target / prerequisites[0]).read_text(encoding="utf-8")
        if "Full recalled long-term memory (historical only)" not in workflow:
            fail("target does not appear to contain the R2 full-memory reasoning input")
        current_prompts = (target / FILES[0]).read_text(encoding="utf-8")
        if "frontend already labels answer as Summary" not in current_prompts:
            fail("target does not appear to contain the R3 presentation contract")

    print("PRECHECK OK: R4 files, hashes, provider boundary, and known prerequisites are valid.")
    print("Compare each live file before copying; merge newer live changes manually.")


if __name__ == "__main__":
    main()

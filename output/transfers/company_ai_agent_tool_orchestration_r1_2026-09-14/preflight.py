"""Read-only preflight for the company AI agent orchestration overlay."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
FILES = (
    "backend/.env.example",
    "backend/app/core/config.py",
    "backend/app/services/ai_model/__init__.py",
    "backend/app/services/ai_model/ai_clients.py",
    "backend/app/services/ai_agent/constants.py",
    "backend/app/services/ai_agent/workflow_state.py",
    "backend/app/services/ai_agent/langgraph_workflow/nodes.py",
    "backend/app/services/ai_agent/langgraph_workflow/edges.py",
    "backend/app/services/ai_agent/langgraph_workflow/workflow.py",
    "backend/app/services/graph/graph_chat_support.py",
    "backend/app/services/graph_chat/chat_service/service.py",
    "backend/app/services/graph_chat/chat_service/verification.py",
    "backend/app/services/memory/tool_trace.py",
    "backend/app/services/shared/constants.py",
)
TARGET_PREREQUISITES = (
    "backend/app/services/ai_agent/tool_execution_guard.py",
    "backend/app/services/graph_chat/chat_service/direct_tools.py",
    "backend/requirements.txt",
)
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
    target = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    missing = [name for name in FILES if not (PACKAGE_ROOT / name).is_file()]
    if missing:
        fail("transfer is missing: " + ", ".join(missing))

    unexpected_sensitive = [
        path.relative_to(PACKAGE_ROOT).as_posix()
        for path in PACKAGE_ROOT.rglob("*")
        if path.is_file()
        and (path.name == ".env" or path.suffix.lower() in {".pem", ".crt", ".key", ".p12", ".pfx"})
    ]
    if unexpected_sensitive:
        fail("sensitive files are present: " + ", ".join(unexpected_sensitive))

    for name in FILES:
        path = PACKAGE_ROOT / name
        text = path.read_text(encoding="utf-8")
        matches = [token for token in BANNED if token in text]
        if matches:
            fail(f"{name} contains prohibited company provider references: {matches}")

    env_text = (PACKAGE_ROOT / "backend/.env.example").read_text(encoding="utf-8")
    for line in ("AI_AGENT=kimi-k2.6", "AI_AGENT_API_KEY=", "AI_AGENT_BASE_URL=https://api.moonshot.ai/v1"):
        if line not in env_text.splitlines():
            fail(f"backend/.env.example is missing exact line: {line}")

    manifest_path = PACKAGE_ROOT / "MANIFEST.sha256"
    manifest = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        manifest[name] = digest
    for name in FILES:
        expected = manifest.get(name)
        actual = sha256(PACKAGE_ROOT / name)
        if expected != actual:
            fail(f"manifest mismatch for {name}")

    if target is not None:
        if not target.is_dir():
            fail(f"target checkout does not exist: {target}")
        missing_prerequisites = [name for name in TARGET_PREREQUISITES if not (target / name).is_file()]
        if missing_prerequisites:
            fail("target is missing prerequisites: " + ", ".join(missing_prerequisites))
        requirements = (target / "backend/requirements.txt").read_text(encoding="utf-8").lower()
        if "openai" not in requirements:
            fail("target backend/requirements.txt does not contain the OpenAI Python SDK")

    print("PRECHECK OK: package files, manifest, provider boundaries, and target prerequisites are valid.")
    print("Review live diffs and merge AI_AGENT* values into the existing .env; do not replace it.")


if __name__ == "__main__":
    main()

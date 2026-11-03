"""Read-only preflight for the company AI agent tool-orchestration R2 overlay."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
FILES = (
    "backend/app/services/ai_agent/constants.py",
    "backend/app/services/ai_agent/langgraph_workflow/nodes.py",
    "backend/app/services/ai_agent/langgraph_workflow/workflow.py",
    "backend/app/services/ai_model/ai_clients.py",
    "backend/app/services/graph/graph_chat_support.py",
    "backend/app/services/graph_chat/chat_service/routing.py",
    "backend/app/services/graph_chat/chat_service/service.py",
    "backend/app/services/shared/constants.py",
)
TARGET_PREREQUISITES = (
    "backend/app/core/config.py",
    "backend/app/services/ai_agent/langgraph_workflow/edges.py",
    "backend/app/services/ai_agent/tool_execution_guard.py",
    "backend/app/services/graph_chat/chat_service/direct_tools.py",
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

    sensitive = [
        path.relative_to(PACKAGE_ROOT).as_posix()
        for path in PACKAGE_ROOT.rglob("*")
        if path.is_file()
        and (path.name == ".env" or path.suffix.lower() in {".pem", ".crt", ".key", ".p12", ".pfx"})
    ]
    if sensitive:
        fail("sensitive files are present: " + ", ".join(sensitive))

    for name in FILES:
        content = (PACKAGE_ROOT / name).read_text(encoding="utf-8")
        matches = [token for token in BANNED if token in content]
        if matches:
            fail(f"{name} contains prohibited company provider references: {matches}")

    constants = (PACKAGE_ROOT / "backend/app/services/ai_agent/constants.py").read_text(encoding="utf-8")
    for contract in ("Relevant Historical Memory", "Recommended Next Steps", "Full recalled long-term memory"):
        if contract not in constants and contract != "Full recalled long-term memory":
            fail(f"detailed reporting contract is missing: {contract}")
    workflow = (PACKAGE_ROOT / "backend/app/services/ai_agent/langgraph_workflow/workflow.py").read_text(encoding="utf-8")
    if "Full recalled long-term memory (historical only)" not in workflow:
        fail("reasoning prompt does not receive full recalled memory")
    routing = (PACKAGE_ROOT / "backend/app/services/graph_chat/chat_service/routing.py").read_text(encoding="utf-8")
    if "routing_policy: Any" not in routing or "apply_route_safety_overrides" not in routing:
        fail("routing contract or backend safety overrides are missing")

    manifest = {}
    for line in (PACKAGE_ROOT / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split("  ", 1)
            manifest[name] = digest
    for name in FILES:
        if manifest.get(name) != sha256(PACKAGE_ROOT / name):
            fail(f"manifest mismatch for {name}")

    if target is not None:
        if not target.is_dir():
            fail(f"target checkout does not exist: {target}")
        absent = [name for name in TARGET_PREREQUISITES if not (target / name).is_file()]
        if absent:
            fail("target is missing R1/current prerequisites: " + ", ".join(absent))
        config = (target / "backend/app/core/config.py").read_text(encoding="utf-8")
        for setting in ("ai_agent", "ai_agent_api_key", "ai_agent_base_url"):
            if setting not in config:
                fail(f"target does not appear to contain R1 setting: {setting}")

    print("PRECHECK OK: R2 files, manifest, reporting contract, routing contract, and provider boundary are valid.")
    print("Review live diffs; preserve the existing .env, TLS settings, certificates, and named volumes.")


if __name__ == "__main__":
    main()


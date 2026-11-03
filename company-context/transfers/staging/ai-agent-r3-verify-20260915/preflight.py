"""Read-only preflight for the graph-chat presentation compatibility overlay."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
FILES = (
    "backend/app/services/ai_agent/constants.py",
    "backend/app/services/ai_agent/langgraph_workflow/nodes.py",
    "backend/app/services/graph/graph_chat_support.py",
    "backend/app/services/shared/constants.py",
)
TARGET_PREREQUISITES = (
    "backend/app/core/config.py",
    "backend/app/services/ai_agent/langgraph_workflow/workflow.py",
    "backend/app/services/ai_model/ai_clients.py",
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

    prompts = (PACKAGE_ROOT / "backend/app/services/ai_agent/constants.py").read_text(encoding="utf-8")
    for required in (
        "frontend already labels answer as Summary",
        "Do not duplicate the raw Results panel",
        "Impact Analysis Summary",
        "Key Observations",
        "Recommended Next Steps",
        "complete evidence brief",
    ):
        if required not in prompts:
            fail(f"presentation contract is missing: {required}")

    verifier = (PACKAGE_ROOT / "backend/app/services/graph/graph_chat_support.py").read_text(encoding="utf-8")
    if "correctedAiExplanation" not in verifier or "originalExplanationChanged" not in verifier:
        fail("verifier explanation-revision compatibility is missing")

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
            fail("target is missing R1/R2 prerequisites: " + ", ".join(absent))
        workflow = (target / "backend/app/services/ai_agent/langgraph_workflow/workflow.py").read_text(encoding="utf-8")
        if "Full recalled long-term memory (historical only)" not in workflow:
            fail("target does not appear to contain the R2 full-memory reasoning input")

    print("PRECHECK OK: R3 presentation, verifier revision, manifest, and provider boundaries are valid.")
    print("Review live diffs and preserve .env, TLS settings, certificates, and named volumes.")


if __name__ == "__main__":
    main()


"""Read-only graph-chat package integrity, prerequisite and provider checks."""
import argparse
import hashlib
from pathlib import Path
import re
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target_repo", type=Path)
    parser.add_argument("--installed", action="store_true")
    args = parser.parse_args()
    package = Path(__file__).resolve().parent
    target = args.target_repo.resolve()
    failures = []
    for line in (package / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        source = package / relative
        if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            failures.append(f"Package hash mismatch: {relative}")
    paths = (package / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines()
    forbidden = re.compile(r"GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai")
    for relative in paths:
        if not relative.startswith("frontend/src/") or ".." in Path(relative).parts:
            failures.append(f"Unexpected production path: {relative}")
            continue
        source = package / relative
        if forbidden.search(source.read_text(encoding="utf-8")):
            failures.append(f"Prohibited package provider reference: {relative}")
        if args.installed:
            deployed = target / relative
            if not deployed.is_file() or deployed.read_bytes() != source.read_bytes():
                failures.append(f"Installed file differs: {relative}")
    contracts = {
        "frontend/src/components/graph/GraphChatDock.tsx": ["GraphChatDock"],
        "frontend/src/components/chat/ChatSessionSelect.tsx": ["ChatSessionSelect"],
        "frontend/src/components/GraphPanel.tsx": ["onCyReady", "ResizeObserver"],
        "frontend/src/hooks/useGraphWorkspace.ts": ["onCyReady", "onClearSelectedSystem", "onChatGraphAction"],
        "frontend/src/styles/index.css": ["graph-workspace.css"],
        "frontend/src/components/chat/ChatResultData.tsx": ["Affected relationships", "Systems by type"],
        "frontend/src/components/chat/ChatToolExplanation.tsx": ["Recommendations"],
        "frontend/src/graph/status.ts": ['"down"'],
        "frontend/src/graph/stylesheet.ts": ["down"],
        "frontend/src/graph/chatGraphAction.ts": ["buildChatGraphAction"],
        "frontend/src/hooks/useGraphChat.ts": ["activeSessionId"],
    }
    for relative, markers in contracts.items():
        source = target / relative
        if not source.is_file():
            failures.append(f"Missing prerequisite: {relative}")
            continue
        text = source.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                failures.append(f"Missing prerequisite marker in {relative}: {marker}")
    backend = target / "backend"
    app = backend / "app"
    if not app.is_dir():
        failures.append("Missing target backend/app for provider-neutral source scan")
    sources = list(app.rglob("*.py")) if app.is_dir() else []
    sources += list(backend.glob("*requirements*.txt")) + list(backend.glob("pyproject.toml"))
    for source in sources:
        if any(part in {"__pycache__", "migrations", "tests"} for part in source.relative_to(backend).parts):
            continue
        for number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
            if forbidden.search(line):
                failures.append(f"Prohibited provider reference: {source.relative_to(target)}:{number}")
    if failures:
        print("Preflight failed:")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS: package hashes, frontend prerequisites, provider-neutral source scan"
          + (", installed production bytes" if args.installed else ""))
    print("Markers cannot prove deployment of earlier revisions; review live diffs and smoke-test.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

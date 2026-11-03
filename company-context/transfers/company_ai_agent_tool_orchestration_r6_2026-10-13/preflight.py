"""Read-only transfer integrity, prerequisite, and company-provider checks."""

import argparse
import ast
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, help="Existing company repository; never modified")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    # The transfer uses .txt because JSON attachments can be blocked in transit.
    # Accept .json too if the recipient renames the manifest after extraction.
    manifest_path = root / "MANIFEST.txt"
    if not manifest_path.is_file():
        manifest_path = root / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors = []
    for name, expected in manifest.items():
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            errors.append(f"Missing or unsafe transfer path: {name}")
        elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            errors.append(f"Hash mismatch: {name}")
    files = (root / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines()
    for name in files:
        if not name.startswith("backend/app/") or not name.endswith(".py") or name not in manifest:
            errors.append(f"Unexpected deployment path: {name}")
            continue
        ast.parse((root / name).read_text(encoding="utf-8"), filename=name)
    forbidden = ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai", "langchain-google-genai")
    scan = [root / name for name in files]
    if args.target:
        target = args.target.resolve()
        prerequisites = {
            "backend/app/services/ai_model/ai_clients.py": ["class AITextClient", "class AIEmbeddingClient", "class AIAgentClient"],
            "backend/app/services/graph_chat/intent_routing.py": ["def has_read_only_information_request"],
            "backend/app/services/ai_agent/workflow_state.py": ["agentDiagnostics"],
            "backend/app/services/graph_chat/chat_service/service.py": ["_build_ai_unavailable_response"],
            "backend/app/repositories/evidence_repository.py": ["def child_sources", "def search_hybrid_chunks"],
        }
        for name, markers in prerequisites.items():
            path = target / name
            contents = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
            if any(marker not in contents for marker in markers):
                errors.append(f"Missing prerequisite or incompatible version: {name}; review README")
        scan.extend((target / "backend/app").rglob("*.py"))
        scan.extend((target / "backend").glob("requirements*.txt"))
        identical = sum((target / name).is_file() and (target / name).read_bytes() == (root / name).read_bytes() for name in files)
        print(f"Target comparison: {identical}/{len(files)} files already identical. Review every remaining diff before copying.")
    for path in scan:
        if any(token in path.read_text(encoding="utf-8-sig") for token in forbidden):
            errors.append(f"Company provider invariant violated: {path}")
    if errors:
        for error in errors:
            print("ERROR:", error)
        raise SystemExit(1)
    print(f"PASS: {len(files)} production files; hashes, syntax and provider scan verified.")
    print("This checks source prerequisites only, not live database schema, model behavior or deployment status.")


if __name__ == "__main__":
    main()

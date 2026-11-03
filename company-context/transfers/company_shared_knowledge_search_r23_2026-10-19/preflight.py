"""Read-only package and target compatibility checks for R23."""

import argparse
import hashlib
from pathlib import Path


BLOCKED = ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai", "langchain-google-genai")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=Path, required=True)
    args = parser.parse_args()
    package = Path(__file__).resolve().parent
    target = args.target.resolve()
    assert (target / "backend/app").is_dir(), "Target is not a company app checkout."
    paths = (package / "FILES_TO_COPY.txt").read_text(encoding="utf-8-sig").splitlines()
    assert paths and len(paths) == len(set(paths)), "Manifest is empty or duplicated."
    for path in paths:
        assert path.startswith("backend/app/") and ".." not in Path(path).parts, path
        source = package / path
        assert source.is_file(), f"Missing packaged source: {path}"
        text = source.read_text(encoding="utf-8")
        assert not any(blocked in text for blocked in BLOCKED), f"Company-incompatible source: {path}"
    hashes = {}
    for line in (package / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, path = line.split("  ", 1)
        hashes[path] = digest
    for path in paths:
        assert hashlib.sha256((package / path).read_bytes()).hexdigest() == hashes[path], path
    config = (target / "backend/app/core/config.py").read_text(encoding="utf-8")
    workflow = (target / "backend/app/services/ai_agent/langgraph_workflow/workflow.py").read_text(encoding="utf-8")
    assert "opensearch_evidence_index" in config, "Apply evidence R22 first."
    assert "queryOperationalData" in workflow or "OperationalDataToolProvider" in workflow, "Apply AI-agent R6 first."
    for source in (target / "backend/app").rglob("*.py"):
        if any(blocked in source.read_text(encoding="utf-8", errors="replace") for blocked in BLOCKED):
            raise AssertionError(f"Resolve active Gemini source before company rebuild: {source}")
    print(f"PASS: {len(paths)} verified production files; target has R22/R6 markers and provider-neutral active source.")


if __name__ == "__main__":
    main()

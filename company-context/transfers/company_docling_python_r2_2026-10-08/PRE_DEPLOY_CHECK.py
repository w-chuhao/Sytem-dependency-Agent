"""Read-only transfer integrity, baseline, and company source checks (stdlib only)."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import sys


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--installed", action="store_true", help="Check copied files instead of the pre-change baseline")
    parser.add_argument("--reviewed-merges", action="store_true", help="Accept byte differences only after manually reviewing and merging them")
    args = parser.parse_args()
    package = Path(__file__).resolve().parent
    target = args.target.resolve()
    failures = []
    manifest = json.loads((package / "MANIFEST.json").read_text(encoding="utf-8"))
    baseline = json.loads((package / "BASELINE.json").read_text(encoding="utf-8"))
    paths = (package / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines()
    for rel, expected in manifest.items():
        path = package / rel
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            failures.append(f"Transfer hash mismatch: {rel}")
    for rel in paths:
        live = target / rel
        if args.installed:
            differs = not live.is_file() or digest(live) != digest(package / rel)
        else:
            expected = baseline[rel]
            differs = (live.exists() if expected is None else not live.is_file() or digest(live) != expected)
            if live.is_file() and digest(live) == digest(package / rel):
                differs = False  # Already applied.
        if differs:
            message = f"Review/merge live difference: {rel}"
            if args.reviewed_merges and live.is_file():
                print("REVIEWED:", message)
            else:
                failures.append(message)

    prerequisites = json.loads((package / "PREREQUISITES.json").read_text(encoding="utf-8"))
    for rel, expected in prerequisites.items():
        path = target / rel
        if not path.is_file():
            failures.append(f"Missing R1 prerequisite: {rel}")
        elif digest(path) != expected and not args.reviewed_merges:
            failures.append(f"Review/merge R1 prerequisite difference: {rel}")

    def source(rel):
        path = target / rel
        if not args.installed and rel in paths:
            path = package / rel
        if not path.is_file():
            failures.append(f"Missing prerequisite: {rel}")
            return ""
        return path.read_text(encoding="utf-8-sig")

    required = {
        "backend/app/services/evidence/conversion/local.py": ["subprocess.run", "timeout=", "HF_HUB_OFFLINE"],
        "backend/app/services/evidence/conversion/local_runner.py": ["download_enabled=False", "disable_network", "enable_remote_services=False"],
        "backend/app/services/evidence/conversion/preparation.py": ["PythonDoclingConverter", "docling_backend"],
        "backend/Dockerfile.evidence-worker": ["/opt/docling-install.py", "USER appuser", "pip check"],
        "backend/requirements-docling.txt": ["torch==2.9.1+cpu", "torchvision==0.24.1+cpu", "==2.92.0"],
        "compose.docling.yaml": ["Dockerfile.evidence-worker", "DOCLING_MODELS_DIR", "--memory-only"],
        "backend/app/services/ai_model/ai_clients.py": ["class AITextClient", "class AIEmbeddingClient", "evidence document section classification"],
        "backend/app/services/evidence/service.py": ["def _sources(", "def _draft_source_batches(", "ConversionArtifacts", "source_ids", "filters=filters"],
        "backend/app/services/evidence/document_processor.py": ["def _profile_from_docx", "def _profile_from_pdf", "def _profile_chunk"],
        "backend/app/services/evidence/retrieval.py": ["document_type", "lifecycle_status"],
        "backend/app/services/memory/ingestion/worker.py": ["--memory-only"],
        "backend/app/evidence_worker.py": ["touch_job", "recover_stalled_jobs"],
        "frontend/src/components/import/EvidenceSectionReview.tsx": ["EvidenceSectionReview"],
        "frontend/src/styles/controls.css": ["evidence-memory-panel", "evidence-section"],
        "frontend/src/api/evidenceApi.ts": ["sourceIds", "getEvidenceFormats", "getEvidencePreview"],
        "frontend/src/hooks/useEvidenceImport.ts": ["preparing", "sourceIds", "getEvidencePreview"],
        "compose.yaml": ["localhost/system-dependency-backend:local", "network_mode: host", "cs-innovation_evidence_uploads", "cs-innovation_htx-postgres-data", "cs-innovation_htx-neo4j-data", "cs-innovation_htx-neo4j-logs"],
    }
    for rel, tokens in required.items():
        content = source(rel)
        for token in tokens:
            if token not in content:
                failures.append(f"Prerequisite contract missing in {rel}: {token}")

    # Validate the effective client/settings pair without loading private .env files.
    config = ast.parse(source("backend/app/core/config.py"))
    fields = {node.target.id for node in ast.walk(config) if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)}
    for field in set(re.findall(r"self\.settings\.(ai_\w+)", source("backend/app/services/ai_model/ai_clients.py"))):
        if field not in fields:
            failures.append(f"Settings missing client field: {field}")

    forbidden = re.compile(r"GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai")
    active = list((target / "backend/app").rglob("*.py"))
    active += [target / "backend/requirements.txt", target / "backend/.env.example"]
    for path in active:
        if not path.is_file():
            continue
        rel = path.relative_to(target).as_posix()
        content = source(rel)
        if forbidden.search(content):
            failures.append(f"Provider-specific active source: {rel}")
        if path.suffix == ".py":
            try:
                ast.parse(content)
            except SyntaxError:
                failures.append(f"Python syntax error: {rel}")
    for rel in paths:
        if rel.endswith(".py"):
            try:
                ast.parse(source(rel))
            except SyntaxError:
                failures.append(f"Python syntax error: {rel}")
    if failures:
        for message in sorted(set(failures)):
            print("FAIL:", message)
        print("Stop before copying/rebuilding. Review differences and resolve missing contracts.")
        return 1
    print(f"PASS: {len(paths)} production paths; integrity and source contracts checked.")
    print("Runtime, volume mounts, SQL migration, image/model availability, and live OCR still require the README checks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

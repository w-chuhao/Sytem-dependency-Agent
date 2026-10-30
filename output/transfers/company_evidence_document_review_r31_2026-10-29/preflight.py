"""Read-only integrity and live-source comparison for the narrow R31 transfer."""
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--target", type=Path, required=True)
parser.add_argument("--installed", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parent
checksums = json.loads((root / "SHA256SUMS.txt").read_text())
baseline = json.loads((root / "BASELINE.txt").read_text())
errors = []
for name, expected in checksums.items():
    if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
        errors.append("Package checksum mismatch: " + name)
    target = args.target / name
    if args.installed:
        if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            errors.append("Installed source differs: " + name)
    elif name in baseline:
        if not target.exists() or hashlib.sha256(target.read_text(encoding="utf-8-sig").replace("\r\n", "\n").encode()).hexdigest() != baseline[name]:
            errors.append("Live source needs comparison/manual merge: " + name)
    elif target.exists():
        errors.append("New path already exists; compare before copying: " + name)
for name in ("backend/app/rag_refresh.py", "backend/app/services/evidence/chunk_hierarchy.py",
             "backend/app/services/knowledge/service.py"):
    if not (args.target / name).exists():
        errors.append("Missing prerequisite: " + name)
for error in errors:
    print(error)
raise SystemExit(1 if errors else 0)

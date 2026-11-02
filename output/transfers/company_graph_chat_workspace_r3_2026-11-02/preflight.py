"""Read-only checks for the saved-chat selector visibility fix."""

import argparse
import hashlib
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--installed", action="store_true")
    args = parser.parse_args()
    package = Path(__file__).resolve().parent
    errors = []
    manifest = "SHA256SUMS.txt" if args.installed else "BASELINE_SHA256SUMS.txt"
    expected, name = (package / manifest).read_text().strip().split("  ", 1)
    target = args.target / name
    if not target.is_file() or digest(target) != expected:
        errors.append(f"Compare/merge required: {name}")
    expected, name = (package / "SHA256SUMS.txt").read_text().strip().split("  ", 1)
    if digest(package / name) != expected:
        errors.append("Transfer CSS integrity mismatch")
    for relative, marker in [
        ("frontend/src/components/chat/ChatSessionSelect.tsx", 'className="chat-session-select"'),
        ("frontend/src/styles/index.css", "graph-workspace.css"),
    ]:
        source = args.target / relative
        if not source.is_file() or marker not in source.read_text(encoding="utf-8"):
            errors.append(f"Missing workspace prerequisite: {relative}")
    for error in errors:
        print(error)
    print("PASS" if not errors else "STOP: review differences before copying/rebuilding.")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())

"""Private, atomically saved model judgments; no credentials enter cache keys."""

import hashlib
import json
import os
from pathlib import Path
import tempfile


def fingerprint(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def write_private_json(path: Path, payload: dict) -> None:
    """Replace only after a complete write, retaining the previous file on failure."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=path.name + ".", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


class JudgmentCache:
    def __init__(self, path: Path | None = None):
        self.path = path
        self.entries = {}
        self.warnings = []
        if path is not None:
            try:
                if not path.exists():
                    return
                payload = json.loads(path.read_text(encoding="utf-8"))
                if payload.get("schemaVersion") != 1 or not isinstance(payload.get("entries"), dict):
                    raise ValueError("Unsupported judge cache.")
                self.entries = payload["entries"]
            except (OSError, ValueError, AttributeError):
                self.warnings.append("invalid_cache_ignored")

    def save(self) -> None:
        if self.path is not None:
            write_private_json(self.path, {"schemaVersion": 1, "entries": self.entries})

"""Shared limits and disposable-storage environment for the company converter."""

import hashlib
import json
import os
from pathlib import Path
import tempfile

VERSION = "2.92.0"
PORT = 5001
MAX_BYTES = 10_000_000
MAX_PAGES = 200
TIMEOUT = 600
FORMATS = {".md": "md", ".markdown": "md", ".html": "html", ".htm": "html",
           ".docx": "docx", ".pptx": "pptx", ".pdf": "pdf",
           ".png": "image", ".jpg": "image", ".jpeg": "image"}
REPO = Path(__file__).resolve().parents[3]
RUNNER = REPO / "backend/app/services/evidence/conversion/local_runner.py"


def digest(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def atomic_text(path, text):
    path = Path(path)
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix=".write-")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def source_fingerprint():
    here = Path(__file__).resolve().parent
    files = sorted(here.glob("*.py")) + [here / "requirements.txt", RUNNER]
    return hashlib.sha256("".join(digest(path) for path in files).encode()).hexdigest()


def runtime_environment(root, inherited=None):
    """No app secrets or proxy credentials cross into the conversion process."""
    inherited = os.environ if inherited is None else inherited
    env = {key: value for key, value in inherited.items()
           if key in {"PATH", "SYSTEMROOT", "WINDIR", "LANG", "LC_ALL", "LD_LIBRARY_PATH"}}
    cache = Path(root) / "cache"
    for path in [Path(root) / "tmp", cache, Path(root) / "home"]:
        path.mkdir(parents=True, exist_ok=True)
    env.update({"HOME": str(Path(root) / "home"), "USERPROFILE": str(Path(root) / "home"),
                "TMPDIR": str(Path(root) / "tmp"),
                "TMP": str(Path(root) / "tmp"), "TEMP": str(Path(root) / "tmp"),
                "XDG_CACHE_HOME": str(cache), "TORCH_HOME": str(cache / "torch"),
                "HF_HOME": str(cache / "huggingface"), "HF_HUB_CACHE": str(cache / "huggingface/hub"),
                "EASYOCR_MODULE_PATH": str(cache / "easyocr"), "DOCLING_CACHE_DIR": str(cache / "docling"),
                "PYTHONPYCACHEPREFIX": str(cache / "pycache"), "PYTHONNOUSERSITE": "1",
                "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
                "CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": "2", "PYTHONIOENCODING": "utf-8"})
    return env

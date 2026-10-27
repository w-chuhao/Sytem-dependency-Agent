"""Run the optional Docling Python runtime in a bounded, isolated process."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any

from .formats import DOCUMENT_FORMATS


class PythonDoclingConverter:
    """Keep model dependencies and their memory lifetime outside the API process."""

    def __init__(self, settings: Any):
        self.settings = settings

    def convert(self, path: Path, filename: str) -> dict[str, Any]:
        suffix = Path(filename).suffix.lower()
        if suffix not in DOCUMENT_FORMATS:
            raise ValueError("This file type is not supported by the Python converter.")
        source = path.resolve(strict=True)
        if source.stat().st_size > self.settings.evidence_max_upload_bytes:
            raise ValueError("The document exceeds the configured upload limit.")
        # The child gets paths and conversion options only, never AI/database credentials.
        request = {
            "source": str(source), "format": DOCUMENT_FORMATS[suffix],
            "version": self.settings.docling_python_version,
            "artifacts": self.settings.docling_artifacts_path,
            "languages": self.settings.docling_ocr_languages,
            "threads": self.settings.docling_num_threads,
            "maxPages": self.settings.docling_max_pages,
            "maxBytes": self.settings.evidence_max_upload_bytes,
        }
        environment = {key: value for key, value in os.environ.items() if key.upper() in {
            "PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "HOME",
            "USERPROFILE", "HOMEDRIVE", "HOMEPATH",
            "LANG", "LC_ALL", "LD_LIBRARY_PATH", "SSL_CERT_FILE", "SSL_CERT_DIR",
        }}
        environment.update({"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1", "OMP_NUM_THREADS": str(request["threads"]),
            "PYTHONIOENCODING": "utf-8", "PYTHONNOUSERSITE": "1"})
        with tempfile.TemporaryDirectory(prefix="docling-conversion-") as temporary:
            directory = Path(temporary)
            request["output"] = str(directory / "result.json")
            input_path = directory / "request.json"
            input_path.write_text(json.dumps(request), encoding="utf-8")
            try:
                completed = subprocess.run(
                    [self.settings.docling_python_executable, str(Path(__file__).with_name("local_runner.py")), str(input_path)],
                    env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, timeout=self.settings.docling_timeout_seconds,
                    check=False,
                )
            except subprocess.TimeoutExpired as error:
                raise ValueError("Local document conversion timed out. Try a smaller document.") from error
            except OSError as error:
                raise ValueError("Docling Python runtime is unavailable. Build the evidence-worker image and check DOCLING_PYTHON_EXECUTABLE.") from error
            output = Path(request["output"])
            if not output.is_file():
                raise ValueError("Local document conversion stopped without a result. Check worker memory and the offline runtime check.")
            try:
                result = json.loads(output.read_text(encoding="utf-8"))
            except (OSError, ValueError) as error:
                raise ValueError("Local document conversion returned an invalid result.") from error
            if not isinstance(result, dict):
                raise ValueError("Local document conversion returned an invalid result.")
            if completed.returncode or result.get("status") != "success":
                messages = {
                    "missing_models": "Local Docling model files are missing. Mount the approved model folder and run the offline runtime check.",
                    "version": "Docling Python version does not match DOCLING_PYTHON_VERSION.",
                    "dependencies": "Docling Python dependencies are incomplete. Rebuild the dedicated evidence-worker image.",
                    "conversion": "Local document conversion failed or was incomplete. Verify the file and offline models.",
                }
                raise ValueError(messages.get(result.get("error"), messages["conversion"]))
            document = result.get("document")
            if not isinstance(document, dict):
                raise ValueError("Local document conversion returned no structured document.")
            return {**document, "_conversion": {"processingSeconds": result.get("processingSeconds"), "warningCount": result.get("warningCount", 0)}}

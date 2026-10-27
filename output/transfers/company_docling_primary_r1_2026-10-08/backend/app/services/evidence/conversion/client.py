"""Bounded HTTP conversion against an internally configured Docling Serve."""

import os
import ssl
from pathlib import Path
from typing import Any

import httpx

from .formats import DOCUMENT_FORMATS


class DoclingClient:
    def __init__(self, settings: Any, client: httpx.Client | None = None):
        self.settings = settings
        self.client = client

    def convert(self, path: Path, filename: str) -> dict[str, Any]:
        options = {
            "from_formats": DOCUMENT_FORMATS[Path(filename).suffix.lower()],
            "to_formats": "json",
            "image_export_mode": "placeholder",
            "do_ocr": "true", "do_table_structure": "true",
            "abort_on_error": "true",
        }
        headers = {"X-Api-Key": self.settings.docling_api_key} if self.settings.docling_api_key else {}
        try:
            with path.open("rb") as stream:
                if self.client is not None:
                    response = self.client.post("/v1/convert/file", data=options, files={"files": (filename, stream)}, headers=headers)
                else:
                    with httpx.Client(base_url=self.settings.docling_url, timeout=httpx.Timeout(self.settings.docling_timeout_seconds, connect=10), trust_env=False, verify=ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE"))) as client:
                        response = client.post("/v1/convert/file", data=options, files={"files": (filename, stream)}, headers=headers)
            response.raise_for_status()
            payload = response.json()
        except httpx.TimeoutException as error:
            raise ValueError("Document conversion timed out. Try a smaller document or retry later.") from error
        except httpx.HTTPError as error:
            raise ValueError("Document conversion service is unavailable or rejected this file.") from error
        except ValueError as error:
            raise ValueError("Document conversion returned an invalid response.") from error
        if not isinstance(payload, dict) or payload.get("status") != "success":
            # Partial OCR must never silently become complete evidence.
            raise ValueError("Document conversion did not complete successfully. Review the file and retry.")
        exported = payload.get("document")
        document = exported.get("json_content") if isinstance(exported, dict) else None
        if not isinstance(document, dict):
            raise ValueError("Document conversion returned no structured document.")
        return {**document, "_conversion": {"processingSeconds": payload.get("processing_time"), "warningCount": len(payload.get("errors") or [])}}

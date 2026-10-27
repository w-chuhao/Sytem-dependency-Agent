"""The application allowlist, independent of Docling's wider format support."""

DOCUMENT_FORMATS = {
    ".pdf": "pdf", ".docx": "docx", ".pptx": "pptx",
    ".md": "md", ".markdown": "md", ".html": "html", ".htm": "html",
    ".png": "image", ".jpg": "image", ".jpeg": "image",
}
DOCUMENT_CATEGORIES = ("incident_report", "system_profile", "general_document")
DOCUMENT_EXTENSIONS = frozenset({*DOCUMENT_FORMATS, ".txt"})
STRUCTURED_EXTENSIONS = frozenset({".csv", ".json"})


def supported_extensions(engine: str) -> list[str]:
    documents = DOCUMENT_EXTENSIONS if engine == "docling" else {".pdf", ".docx", ".txt"}
    return sorted(set(documents) | STRUCTURED_EXTENSIONS)

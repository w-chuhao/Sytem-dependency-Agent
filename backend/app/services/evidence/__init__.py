"""Categorized evidence upload, ingestion, and memory-promotion services."""

# Loading the service while importing a sibling OpenSearch module creates a
# cycle through memory ingestion and long-term memory projection. Keep the
# package-level export for callers, but resolve it only when requested.
def __getattr__(name: str):
    if name == "EvidenceService":
        from .service import EvidenceService

        return EvidenceService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = ["EvidenceService"]

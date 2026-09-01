"""Normalization and response mapping for long-term-memory metadata."""

from datetime import datetime
from typing import Any, Callable

from .constants import DEFAULT_MEMORY_SCOPE_ID


OPTIONAL_ARRAY_FIELDS = {
    "symptomLabels": "symptom_labels",
    "causeLabels": "cause_labels",
    "resolutionLabels": "resolution_labels",
    "dependencyPathSystemIds": "dependency_path_system_ids",
}


def normalize_string_list(
    value: Any,
    *,
    max_items: int = 20,
    max_length: int = 120,
    reject: Callable[[str], bool] | None = None,
    casefold_output: bool = False,
    case_insensitive_dedupe: bool = False,
) -> list[str]:
    """Trim and de-duplicate a bounded list while preserving its order."""
    if not isinstance(value, list):
        return []
    normalized = []
    seen = set()
    for item in value:
        text = " ".join(str(item or "").split())[:max_length].rstrip()
        key = text.casefold() if case_insensitive_dedupe or casefold_output else text
        if not text or key in seen or (reject and reject(text)):
            continue
        seen.add(key)
        normalized.append(key if casefold_output else text)
        if len(normalized) >= max_items:
            break
    return normalized


def optional_datetime(value: Any) -> datetime | None:
    """Parse an optional ISO-8601 datetime, returning None for invalid input."""
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def normalize_optional_metadata(
    proposal: dict[str, Any],
    *,
    reject: Callable[[str], bool] | None = None,
) -> dict[str, Any]:
    """Return canonical optional metadata in proposal-style camelCase keys."""
    incident_class = " ".join(str(proposal.get("incidentClass") or "").split())[:120].rstrip().casefold()
    if incident_class and reject and reject(incident_class):
        incident_class = ""
    return {
        "symptomLabels": normalize_string_list(
            proposal.get("symptomLabels"), reject=reject, casefold_output=True
        ),
        "causeLabels": normalize_string_list(
            proposal.get("causeLabels"), reject=reject, casefold_output=True
        ),
        "resolutionLabels": normalize_string_list(
            proposal.get("resolutionLabels"), reject=reject, casefold_output=True
        ),
        "incidentClass": incident_class,
        "dependencyPathSystemIds": normalize_string_list(
            proposal.get("dependencyPathSystemIds"),
            reject=reject,
            case_insensitive_dedupe=True,
        ),
        "sourceTimestamp": optional_datetime(proposal.get("sourceTimestamp")),
    }


def metadata_to_repository(proposal: dict[str, Any]) -> dict[str, Any]:
    """Map normalized proposal metadata to repository column names."""
    normalized = normalize_optional_metadata(proposal)
    return {
        "symptom_labels": normalized["symptomLabels"] or None,
        "cause_labels": normalized["causeLabels"] or None,
        "resolution_labels": normalized["resolutionLabels"] or None,
        "incident_class": normalized["incidentClass"] or None,
        "dependency_path_system_ids": normalized["dependencyPathSystemIds"] or None,
        "source_timestamp": normalized["sourceTimestamp"],
    }


def metadata_embedding_lines(proposal: dict[str, Any]) -> list[str]:
    """Build compact searchable lines for populated optional metadata."""
    normalized = normalize_optional_metadata(proposal)
    lines = []
    for key in ("symptomLabels", "causeLabels", "resolutionLabels", "dependencyPathSystemIds"):
        if normalized[key]:
            lines.append(f"{key}: {', '.join(normalized[key])}")
    if normalized["incidentClass"]:
        lines.append(f"incidentClass: {normalized['incidentClass']}")
    if normalized["sourceTimestamp"]:
        lines.append(f"sourceTimestamp: {normalized['sourceTimestamp'].isoformat()}")
    return lines


def map_memory_row(row: dict[str, Any]) -> dict[str, Any]:
    """Map a database row into the stable frontend-facing memory shape."""
    return {
        "type": "long_term_memory",
        "memoryId": str(row.get("id")),
        "scopeId": row.get("scope_id") or DEFAULT_MEMORY_SCOPE_ID,
        "userId": row.get("user_id"),
        "memoryType": row.get("memory_type"),
        "title": row.get("title"),
        "summary": row.get("summary"),
        # Preserve the structured incident facts used to answer historical
        # questions. The final answer verifier needs the same evidence that
        # the investigating agent received; a title and summary alone are not
        # enough to assess a date, cause, or resolution claim.
        "details": row.get("details") if isinstance(row.get("details"), dict) else {},
        "status": row.get("status"),
        "systemIds": list(row.get("system_ids") or []),
        "symptomLabels": list(row.get("symptom_labels") or []),
        "causeLabels": list(row.get("cause_labels") or []),
        "resolutionLabels": list(row.get("resolution_labels") or []),
        "incidentClass": row.get("incident_class"),
        "dependencyPathSystemIds": list(row.get("dependency_path_system_ids") or []),
        "sourceTimestamp": row["source_timestamp"].isoformat() if row.get("source_timestamp") else None,
        "confidence": float(row.get("confidence") or 0),
        "evidenceReferences": row.get("evidence_references") or [],
        "similarity": float(row["similarity"]) if row.get("similarity") is not None else None,
        "matchReason": row.get("match_reason"),
        "retrievalEvaluation": row.get("retrieval_evaluation"),
        "chunkId": str(row.get("chunk_id")) if row.get("chunk_id") else None,
        "chunkIndex": row.get("chunk_index"),
        "chunkText": row.get("chunk_text"),
        "createdAt": row["created_at"].isoformat() if row.get("created_at") else None,
        "updatedAt": row["updated_at"].isoformat() if row.get("updated_at") else None,
    }


def proposal_from_row(row: dict[str, Any]) -> dict[str, Any]:
    """Rebuild a validation proposal from a persisted memory row."""
    return {
        "memoryType": row.get("memory_type"),
        "title": row.get("title"),
        "summary": row.get("summary"),
        "details": row.get("details") if isinstance(row.get("details"), dict) else {},
        "systemIds": list(row.get("system_ids") or []),
        "symptomLabels": list(row.get("symptom_labels") or []),
        "causeLabels": list(row.get("cause_labels") or []),
        "resolutionLabels": list(row.get("resolution_labels") or []),
        "incidentClass": row.get("incident_class") or "",
        "dependencyPathSystemIds": list(row.get("dependency_path_system_ids") or []),
        "sourceTimestamp": row.get("source_timestamp"),
        "evidenceReferences": row.get("evidence_references") or [],
        "confidence": row.get("confidence"),
        "embeddingText": row.get("embedding_text") or "",
        "expiresAt": row.get("expires_at"),
    }

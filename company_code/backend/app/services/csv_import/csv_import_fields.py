"""Field normalization helpers for the dependency CSV importer."""

import re
from typing import Any


CANONICAL_IMPORT_HEADERS = [
    "source_system_id",
    "source_node_name",
    "source_node_type",
    "target_node_name",
    "target_node_type",
    "protocol",
    "propagate",
]

CSV_FIELD_PATTERNS = {
    "sourceNodeName": [
        re.compile(r"^source_node_name$"),
        re.compile(r"^source_display_name$"),
        re.compile(r"^source_name$"),
    ],
    "sourceNodeType": [
        re.compile(r"^source_node_type$"),
        re.compile(r"^source_system_type$"),
        re.compile(r"^source_type$"),
    ],
    "targetNodeName": [
        re.compile(r"^target_node_name$"),
        re.compile(r"^target_display_name$"),
        re.compile(r"^target_name$"),
        re.compile(r"^target_system_id$"),
    ],
    "targetNodeType": [
        re.compile(r"^target_node_type$"),
        re.compile(r"^target_system_type$"),
        re.compile(r"^target_type$"),
    ],
    "protocol": [
        re.compile(r"^protocol$"),
        re.compile(r"^communication_protocol$"),
    ],
    "sourceSystemId": [re.compile(r"^source_system_id$")],
    "propagate": [re.compile(r"^propagate$"), re.compile(r"^cascade$")],
}

LEGACY_HEADERS = {
    "source_display_name",
    "source_system_type",
    "source_tier",
    "source_component_kind",
    "source_owner_domain",
    "target_system_id",
    "target_display_name",
    "target_system_type",
    "target_tier",
    "target_component_kind",
    "target_owner_domain",
    "interaction_type",
    "impact",
    "reason",
}


def parse_boolean(value: Any) -> bool | None:
    """Convert strict CSV boolean text to a Python boolean."""

    normalized = str(value if value is not None else "").strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    return None


def normalize_system_type(value: Any) -> str:
    """Canonicalize the supported Internal/External system types."""

    text = str(value or "").strip()
    if text.lower() == "internal":
        return "Internal"
    if text.lower() == "external":
        return "External"
    return text


def normalize_node_name(value: Any) -> str:
    """Build the globally unique comparison value for a node name."""

    return re.sub(r"[^a-z0-9]+", "", str(value or "").strip().lower())


def slugify_node_name(value: Any) -> str:
    """Build a readable stable-ID candidate for a newly created node."""

    slug = re.sub(r"[^a-z0-9]+", "-", str(value or "").strip().lower()).strip("-")
    return slug or "system"


def normalize_header(header: Any) -> str:
    """Normalize a CSV header for exact pattern matching."""

    return re.sub(r"^_+|_+$", "", re.sub(r"[^a-z0-9]+", "_", str(header or "").strip().lower()))


def read_first_value(row: dict[str, Any], patterns: list[re.Pattern]) -> str:
    """Return the first non-empty field matching the supplied patterns."""

    for header, value in row.items():
        if str(value or "").strip() and any(pattern.search(header) for pattern in patterns):
            return str(value).strip()
    return ""

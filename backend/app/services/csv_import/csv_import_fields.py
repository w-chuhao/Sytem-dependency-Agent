"""Service-layer logic for csv import fields."""

import re
from typing import Any


CSV_FIELD_PATTERNS = {
    "sourceSystemId": [
        re.compile(r"^(source|from|upstream)_?(system_?)?(id)?$"),
        re.compile(r"^system_a$"),
        re.compile(r"^parent(_system)?$"),
    ],
    "targetSystemId": [
        re.compile(r"^(target|to|downstream)_?(system_?)?(id)?$"),
        re.compile(r"^system_b$"),
        re.compile(r"^child(_system)?$"),
        re.compile(r"^affected(_system)?$"),
    ],
    "sourceSystemType": [
        re.compile(r"^source.*type$"),
        re.compile(r"^from.*type$"),
        re.compile(r"^system_a_type$"),
    ],
    "targetSystemType": [
        re.compile(r"^target.*type$"),
        re.compile(r"^to.*type$"),
        re.compile(r"^system_b_type$"),
    ],
    "sourceDisplayName": [re.compile(r"^source.*display.*name$"), re.compile(r"^source.*name$")],
    "targetDisplayName": [re.compile(r"^target.*display.*name$"), re.compile(r"^target.*name$")],
    "sourceTier": [re.compile(r"^source.*tier$")],
    "targetTier": [re.compile(r"^target.*tier$")],
    "sourceComponentKind": [re.compile(r"^source.*component.*kind$"), re.compile(r"^source.*kind$")],
    "targetComponentKind": [re.compile(r"^target.*component.*kind$"), re.compile(r"^target.*kind$")],
    "sourceOwnerDomain": [re.compile(r"^source.*owner.*domain$"), re.compile(r"^source.*domain$")],
    "targetOwnerDomain": [re.compile(r"^target.*owner.*domain$"), re.compile(r"^target.*domain$")],
    "protocol": [re.compile(r"protocol"), re.compile(r"interface"), re.compile(r"channel")],
    "interactionType": [re.compile(r"interaction.*type"), re.compile(r"dependency.*type")],
    "impact": [re.compile(r"^impact$"), re.compile(r"criticality"), re.compile(r"severity")],
    "propagate": [re.compile(r"propagate"), re.compile(r"cascade"), re.compile(r"transitive")],
    "reason": [re.compile(r"reason"), re.compile(r"description"), re.compile(r"explanation")],
}


# Converts common string boolean values into bool or None.
def parse_boolean(value: Any) -> bool | None:
    """Perform parse boolean."""
    normalized = str(value if value is not None else "").strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    return None


# Normalizes system type text into Internal or External when recognized.
def normalize_system_type(value: Any) -> str:
    """Perform normalize system type."""
    text = str(value or "").strip()
    normalized = text.lower()
    if normalized == "internal":
        return "Internal"
    if normalized == "external":
        return "External"
    return text


# Normalizes CSV enum-style values into the lowercase tokens used by graph metadata.
def normalize_token(value: Any) -> str:
    """Perform normalize token."""
    return str(value or "").strip().lower().replace(" ", "_").replace("-", "_")


# Normalizes tier values while accepting common CSV shorthand.
def normalize_tier(value: Any) -> str:
    """Perform normalize tier."""
    normalized = normalize_token(value)
    if normalized == "db":
        return "database"
    return normalized


# Normalizes a CSV header for field-pattern matching.
def normalize_header(header: Any) -> str:
    """Perform normalize header."""
    return re.sub(r"^_+|_+$", "", re.sub(r"[^a-z0-9]+", "_", str(header or "").strip().lower()))


# Returns the first non-empty value matching any candidate CSV field name.
def read_first_value(row: dict[str, Any], patterns: list[re.Pattern]) -> str:
    """Perform read first value."""
    for header, value in row.items():
        if not value:
            continue
        if any(pattern.search(header) for pattern in patterns):
            return str(value).strip()
    return ""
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
    "protocol": [re.compile(r"protocol"), re.compile(r"interface"), re.compile(r"channel")],
    "propagate": [re.compile(r"propagate"), re.compile(r"cascade"), re.compile(r"transitive")],
}


def parse_boolean(value: Any) -> bool | None:
    normalized = str(value if value is not None else "").strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    return None


def normalize_system_type(value: Any) -> str:
    text = str(value or "").strip()
    normalized = text.lower()
    if normalized == "internal":
        return "Internal"
    if normalized == "external":
        return "External"
    return text


def normalize_header(header: Any) -> str:
    return re.sub(r"^_+|_+$", "", re.sub(r"[^a-z0-9]+", "_", str(header or "").strip().lower()))


def read_first_value(row: dict[str, Any], patterns: list[re.Pattern]) -> str:
    for header, value in row.items():
        if not value:
            continue
        if any(pattern.search(header) for pattern in patterns):
            return str(value).strip()
    return ""

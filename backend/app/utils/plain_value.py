"""Utility helpers for plain value."""

from collections.abc import Mapping
from typing import Any


# Recursively converts Neo4j driver values into JSON-serializable Python values.
def to_plain_value(value: Any) -> Any:
    """Perform to plain value."""
    if value is None or isinstance(value, str | int | float | bool):
        return value

    if hasattr(value, "to_native"):
        return value.to_native()

    if isinstance(value, Mapping):
        return {key: to_plain_value(item) for key, item in value.items()}

    if isinstance(value, list | tuple | set):
        return [to_plain_value(item) for item in value]

    if hasattr(value, "__iter__") and not isinstance(value, str | bytes):
        try:
            return [to_plain_value(item) for item in value]
        except TypeError:
            pass

    return str(value)
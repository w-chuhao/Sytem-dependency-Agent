"""Deterministic record reduction; never truncate serialized JSON or identifiers."""

from copy import deepcopy
from typing import Any, Callable


TEXT_FIELDS = {"text", "excerpt", "content", "passage", "passageText", "chunkText"}
ROW_FIELDS = {"items", "rows", "nodes", "edges", "sample", "sampleRows", "nodeSample", "edgeSample"}


def reduce_to_fit(value: Any, fits: Callable[[Any], bool], *, section: str) -> Any | None:
    """Keep full records when possible; otherwise select complete rows or verbatim text.

    Memory details and session hints are atomic. A partial cause/resolution or
    identifier can change meaning, so those records are omitted instead.
    """
    if fits(value):
        return value
    if section not in {"current_evidence", "conversation"}:
        return None
    if isinstance(value, list):
        def project(size):
            return {"items": value[:size], "contextCoverage": {
                "returned": len(value), "included": size, "omitted": len(value) - size,
                "complete": size == len(value),
            }}
        return largest_fitting(len(value), project, fits)
    if not isinstance(value, dict):
        return None
    row_keys = [key for key in value if key in ROW_FIELDS and isinstance(value[key], list)]
    if row_keys:
        def project(size):
            result = deepcopy(value)
            for key in row_keys:
                result[key] = value[key][:size]
            # Graph edges must not point at nodes removed from this prompt view.
            if "nodes" in row_keys and "edges" in row_keys:
                ids = {str(node.get("id") or node.get("systemId")) for node in result["nodes"] if isinstance(node, dict)}
                result["edges"] = [edge for edge in result["edges"] if isinstance(edge, dict)
                                   and str(edge.get("from") or edge.get("source")) in ids
                                   and str(edge.get("to") or edge.get("target")) in ids]
            result["contextCoverage"] = {key: {
                "returned": len(value[key]), "included": len(result[key]),
                "omitted": len(value[key]) - len(result[key]), "complete": len(result[key]) == len(value[key]),
            } for key in row_keys}
            return result
        return largest_fitting(max(len(value[key]) for key in row_keys), project, fits)
    text_keys = [key for key, item in value.items() if key in TEXT_FIELDS and isinstance(item, str)]
    if section == "conversation":
        text_keys = [key for key in ("message", "content", "answer") if isinstance(value.get(key), str)]
    if not text_keys:
        return None

    def project(size):
        result = deepcopy(value)
        for key in text_keys:
            result[key] = value[key][:size]
        result["contextTruncation"] = {key: {"includedChars": len(result[key]), "originalChars": len(value[key])}
                                       for key in text_keys if len(result[key]) < len(value[key])}
        return result
    # Do not send an empty excerpt with a citation and pretend it is evidence.
    length = max(len(value[key]) for key in text_keys)
    return largest_fitting(length, project, fits, minimum=min(128, length))


def largest_fitting(length: int, project: Callable, fits: Callable, minimum: int = 1) -> Any | None:
    low, high, best = minimum, length, None
    while low <= high:
        middle = (low + high) // 2
        candidate = project(middle)
        if fits(candidate):
            best = candidate
            low = middle + 1
        else:
            high = middle - 1
    return best

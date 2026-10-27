"""Literal phrase diagnostics; indices refer to the original case reference list."""


def unique_phrase_indices(spans: list[str]) -> list[int]:
    """Count duplicate normalized reference phrases once without renumbering them."""
    seen = set()
    indices = []
    for index, span in enumerate(spans):
        normalized = " ".join(span.casefold().split())
        if normalized and normalized not in seen:
            seen.add(normalized)
            indices.append(index)
    return indices


def matched_phrase_indices(text: str, spans: list[str]) -> list[int]:
    """Match whole reference phrases within one passage, never across boundaries."""
    normalized = " ".join(text.casefold().split())
    return [
        index for index in unique_phrase_indices(spans)
        if " ".join(spans[index].casefold().split()) in normalized
    ]

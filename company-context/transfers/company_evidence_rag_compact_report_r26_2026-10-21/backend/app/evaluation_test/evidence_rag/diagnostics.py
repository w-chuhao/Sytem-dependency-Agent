"""Literal answer coverage per retrieved passage, independent of ranking scores."""

from typing import Any


def first_answer_hit(passages, expected_spans: list[str]) -> dict[str, Any]:
    """Accumulate whole-phrase matches and stop reading passages at the first hit."""
    missing = {}
    for span in expected_spans:
        normalized = " ".join(span.casefold().split())
        if normalized:
            missing.setdefault(normalized, span)
    checked = 0
    if missing:
        for checked, passage in enumerate(passages, 1):
            text = " ".join(str(passage.get("text") or "").casefold().split())
            missing = {phrase: original for phrase, original in missing.items() if phrase not in text}
            if not missing:
                return {"firstCompleteAnswerRank": checked, "checkedRanks": checked, "missingAnswerSpans": []}
    return {
        "firstCompleteAnswerRank": None, "checkedRanks": checked,
        "missingAnswerSpans": list(missing.values()),
    }


def phrase_coverage(texts: list[str], expected_spans: list[Any]) -> dict[str, Any]:
    """Match unique normalized phrases within individual passages only."""
    unique = {}
    for span in expected_spans:
        normalized = " ".join(str(span).casefold().split())
        if normalized:
            unique.setdefault(normalized, str(span))
    normalized_texts = [" ".join(text.casefold().split()) for text in texts]
    matched, missing = [], []
    for phrase, original in unique.items():
        (matched if any(phrase in text for text in normalized_texts) else missing).append(original)
    return {
        "score": round(len(matched) / len(unique), 4) if unique else None,
        "matchedAnswerSpans": matched, "missingAnswerSpans": missing,
        "matchedAnswerSpanCount": len(matched), "expectedAnswerSpanCount": len(unique),
        "method": "normalized_literal_phrase_match",
    }


def answer_coverage(text: str, expected_spans: list[Any]) -> dict[str, Any]:
    """Check required phrases as substrings; surrounding text never penalizes a hit.

    This is phrase coverage, not semantic correctness or citation verification.
    No-answer cases have no labelled phrases and therefore no coverage verdict.
    """
    coverage = phrase_coverage([text], expected_spans)
    return {
        **coverage,
        "answerCoverage": (
            "unlabelled" if coverage["score"] is None else
            "full" if coverage["score"] == 1 else "partial" if coverage["score"] else "none"
        ),
        "textCharacterCount": len(text),
    }

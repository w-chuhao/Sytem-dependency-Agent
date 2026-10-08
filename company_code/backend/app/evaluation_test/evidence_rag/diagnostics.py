"""Literal answer coverage per retrieved passage, independent of ranking scores."""

from typing import Any


def answer_coverage(text: str, expected_spans: list[Any]) -> dict[str, Any]:
    """Check required phrases as substrings; surrounding text never penalizes a hit.

    This is phrase coverage, not semantic correctness or citation verification.
    No-answer cases have no labelled phrases and therefore no coverage verdict.
    """
    normalized = " ".join(text.casefold().split())
    matched, missing = [], []
    for span in expected_spans:
        phrase = str(span)
        expected = " ".join(phrase.casefold().split())
        (matched if expected and expected in normalized else missing).append(phrase)
    return {
        "answerCoverage": (
            "unlabelled" if not expected_spans else
            "full" if not missing else "partial" if matched else "none"
        ),
        "matchedAnswerSpans": matched,
        "missingAnswerSpans": missing,
        "matchedAnswerSpanCount": len(matched),
        "expectedAnswerSpanCount": len(expected_spans),
        "textCharacterCount": len(text),
    }

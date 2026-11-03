"""Load, validate, and score user-authored uploaded-evidence RAG cases."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from .diagnostics import matched_phrase_indices
from .metrics import evaluate_metrics, passage_judgments, validate_relevance_judgments


OUTCOMES = {"answer", "answer_with_graph_context", "insufficient_evidence"}
PLACEHOLDER_PATTERN = re.compile(r"<[^>]+>")
FILTER_FIELDS = {"documentType", "lifecycleStatus", "sourceDate"}


def load_cases(path: Path, *, require_filled: bool = False) -> dict[str, Any]:
    """Load a case file and reject malformed or unfinished live inputs."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError(f"Evidence RAG case file was not found: {path}") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Evidence RAG case file is not valid JSON: {error.msg}") from error
    validate_cases(payload)
    if require_filled and _contains_placeholder(payload.get("cases")):
        raise ValueError("Evidence RAG case file still contains <placeholder> values.")
    return payload


def validate_cases(payload: Any) -> None:
    """Validate the portable evaluation-case contract without accessing services."""
    if not isinstance(payload, dict):
        raise ValueError("Evidence RAG case payload must be an object.")
    cases = payload.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("Evidence RAG case payload must contain at least one case.")

    seen_case_ids: set[str] = set()
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, dict):
            raise ValueError(f"Evidence RAG case {index} must be an object.")
        case_id = _required_text(case, "caseId", index)
        if case_id in seen_case_ids:
            raise ValueError(f"Evidence RAG case IDs must be unique: {case_id}")
        seen_case_ids.add(case_id)
        validate_relevance_judgments(case)
        _required_text(case, "question", index)
        outcome = _required_text(case, "expectedOutcome", index)
        if outcome not in OUTCOMES:
            raise ValueError(f"Evidence RAG case {case_id} has unsupported expectedOutcome: {outcome}")

        for field in ("systemIds", "expectedSourceIds", "expectedChunkIds", "expectedAnswerSpans", "expectedCitations"):
            if not isinstance(case.get(field), list):
                raise ValueError(f"Evidence RAG case {case_id} must define {field} as a list.")
        for field in ("systemIds", "expectedSourceIds", "expectedChunkIds"):
            if any(not isinstance(value, str) or not value.strip() for value in case[field]):
                raise ValueError(f"Evidence RAG case {case_id} {field} must contain non-empty strings.")
        if case.get("standaloneRetrievalQuery") is not None and not isinstance(
            case["standaloneRetrievalQuery"], str
        ):
            raise ValueError(f"Evidence RAG case {case_id} has an invalid standaloneRetrievalQuery.")
        if not isinstance(case.get("filters"), dict):
            raise ValueError(f"Evidence RAG case {case_id} must define filters as an object.")
        unsupported_filters = set(case["filters"]) - FILTER_FIELDS
        if unsupported_filters:
            raise ValueError(
                f"Evidence RAG case {case_id} has unsupported filters: {', '.join(sorted(unsupported_filters))}."
            )
        source_date = str(case["filters"].get("sourceDate") or "").strip()
        if source_date:
            try:
                date.fromisoformat(source_date)
            except ValueError as error:
                raise ValueError(f"Evidence RAG case {case_id} has an invalid sourceDate.") from error
        if not isinstance(case.get("conversationHistory"), list):
            raise ValueError(f"Evidence RAG case {case_id} must define conversationHistory as a list.")

        if outcome == "insufficient_evidence":
            for field in ("expectedSourceIds", "expectedChunkIds", "expectedAnswerSpans", "expectedCitations"):
                if case[field]:
                    raise ValueError(f"Insufficient-evidence case {case_id} must leave {field} empty.")
        elif not case["expectedAnswerSpans"]:
            raise ValueError(f"Answer case {case_id} must define at least one expectedAnswerSpans value.")
        if any(not isinstance(span, str) or not span.strip() for span in case["expectedAnswerSpans"]):
            raise ValueError(f"Evidence RAG case {case_id} expectedAnswerSpans must contain non-empty strings.")

        for citation in case["expectedCitations"]:
            if not isinstance(citation, dict) or not str(citation.get("sourceId") or "").strip() or not str(citation.get("chunkId") or "").strip():
                raise ValueError(f"Evidence RAG case {case_id} has an invalid expected citation.")


def evaluate_case(
    retrieval_service: Any,
    case: dict[str, Any],
    *,
    scope_id: str,
    limit: int = 5,
) -> dict[str, Any]:
    """Search once and score every returned rank without constructing a text client."""
    validate_cases({"cases": [case]})
    limit = max(1, min(20, int(limit)))
    system_ids = [item.strip() for item in case["systemIds"] if item.strip()]
    query = str(case.get("standaloneRetrievalQuery") or "").strip() or case["question"].strip()
    filters = {
        key: str(value).strip() for key, value in case["filters"].items()
        if str(value or "").strip()
    }
    results = retrieval_service.search(
        query=query, scope_id=scope_id, system_ids=system_ids, filters=filters, limit=limit,
    )
    # A broken search contract is an execution failure, never an empty-search hit.
    if not isinstance(results, list) or any(
        not isinstance(item, dict)
        or not isinstance(item.get("sourceId"), str) or not item["sourceId"].strip()
        or not isinstance(item.get("chunkId"), str) or not item["chunkId"].strip()
        for item in results
    ):
        raise ValueError(f"Evidence retrieval returned invalid passages for case {case['caseId']}.")
    results = results[:limit]
    passages = []
    for rank, (item, judgment) in enumerate(zip(results, passage_judgments(case, results)), 1):
        passage = {
            "rank": rank,
            "sourceId": item["sourceId"],
            "chunkId": item["chunkId"],
            "citation": item.get("citation") or "",
            "text": str(item.get("text") or ""),
            "scores": {
                "semantic": item.get("semanticScore"),
                "lexical": item.get("lexicalScore"),
                "hybrid": item.get("hybridScore"),
            },
            **judgment,
            "matchedPhraseIndices": matched_phrase_indices(
                str(item.get("text") or ""), case["expectedAnswerSpans"],
            ),
        }
        for field in (
            "filename", "section", "pageNumbers", "tableNumbers", "slideNumbers",
            "systemIds", "provenance", "chunkType", "documentType", "lifecycleStatus", "sourceDate",
        ):
            if item.get(field):
                passage[field] = item[field]
        passages.append(passage)
    references = {field: case[field] for field in (
        "expectedSourceIds", "expectedChunkIds", "expectedCitations",
    )}
    if "relevanceJudgments" in case:
        references["relevanceJudgments"] = case["relevanceJudgments"]
    result = {
        "caseId": case["caseId"],
        "question": case["question"],
        "retrievalQuery": query,
        "appliedFilters": filters,
        "configuredSystemIds": system_ids,
        "expectedOutcome": case["expectedOutcome"],
        "expectedAnswerSpans": case["expectedAnswerSpans"],
        "referenceLabels": references,
        "resultCount": len(passages),
        "retrievedTopK": passages,
    }
    if case["expectedOutcome"] != "insufficient_evidence":
        result["metrics"] = evaluate_metrics(case, passages, limit)
    return result


def _required_text(case: dict[str, Any], field: str, index: int) -> str:
    value = case.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Evidence RAG case {index} must define {field} as non-empty text.")
    return value.strip()


def _contains_placeholder(value: Any) -> bool:
    if isinstance(value, str):
        return bool(PLACEHOLDER_PATTERN.search(value))
    if isinstance(value, dict):
        return any(_contains_placeholder(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_placeholder(item) for item in value)
    return False

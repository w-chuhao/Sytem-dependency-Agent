"""Load, validate, and score user-authored uploaded-evidence RAG cases."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from time import perf_counter
from typing import Any

from .diagnostics import answer_coverage, first_answer_hit
from .expansion import expand_context, validate_policy
from .metrics import evaluate_metrics, passage_judgments, reviewed_precision, validate_relevance_judgments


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
    limit: int = 10,
    detailed: bool = True,
    relevance_judge: Any | None = None,
    context_service: Any | None = None,
    context_anchors: int = 0,
    context_window: int = 1,
) -> dict[str, Any]:
    """Measure one document search, with no answer generation or second search."""
    validate_cases({"cases": [case]})
    validate_policy(context_anchors, context_window)
    limit = max(1, min(10, int(limit)))
    system_ids = [str(item).strip() for item in case.get("systemIds") or [] if str(item).strip()]
    query = str(case.get("standaloneRetrievalQuery") or case["question"]).strip()
    filters = {
        str(key): str(value) for key, value in (case.get("filters") or {}).items()
        if str(value or "").strip()
    }
    result = {
        "caseId": case["caseId"], "question": case["question"], "scopeId": scope_id,
        "retrievalQuery": query, "expectedOutcome": case["expectedOutcome"],
        "conversationHistory": case.get("conversationHistory") or [],
        "configuredSystemIds": system_ids, "appliedFilters": filters,
        "expectedSourceIds": case.get("expectedSourceIds") or [],
        "expectedChunkIds": case.get("expectedChunkIds") or [],
        "expectedCitations": case.get("expectedCitations") or [],
        "expectedAnswerSpans": case.get("expectedAnswerSpans") or [],
        "retrievalLimit": limit, "status": "completed",
        "retrievedTopK": [], "metricsByK": {},
    }
    started = perf_counter()
    backend = None
    try:
        arguments = dict(query=query, scope_id=scope_id, system_ids=system_ids, filters=filters, limit=limit)
        if callable(getattr(retrieval_service, "search_with_backend", None)):
            rows, backend = retrieval_service.search_with_backend(**arguments)
        else:
            rows = retrieval_service.search(**arguments)
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise TypeError("Evidence search must return a list of passage objects.")
    except Exception as error:
        result.update(status="error", error=str(error) or type(error).__name__)
        rows = []
    result["searchLatencyMs"] = round((perf_counter() - started) * 1000, 3)
    settings = getattr(retrieval_service, "settings", None)
    configured = getattr(settings, "evidence_search_backend", None)
    expects_opensearch = configured == "opensearch" or (
        configured == "auto" and bool(getattr(settings, "opensearch_url", None))
    )
    result["searchBackend"] = backend
    result["fallbackUsed"] = (
        backend == "postgres" if expects_opensearch and backend is not None else
        False if backend is not None and configured in {"auto", "postgres"} else None
    )
    if result["status"] == "error":
        return result

    rows = rows[:limit]
    spans = result["expectedAnswerSpans"]
    result.update(returnedCount=len(rows), **first_answer_hit(rows, spans))
    phrase_count = len({" ".join(span.casefold().split()) for span in spans if span.strip()})
    rank = result["firstCompleteAnswerRank"]
    result["phraseCoverage"] = (
        round((phrase_count - len(result["missingAnswerSpans"])) / phrase_count, 4) if phrase_count else None
    )
    result["answerReciprocalRank"] = round(1 / rank, 4) if rank else 0.0 if phrase_count else None
    result["reviewedPrecision"] = reviewed_precision(case, rows, limit)
    if relevance_judge is not None:
        result["aiPrecision"] = relevance_judge.judge_case(case, rows, scope_id=scope_id, limit=limit)
    if context_anchors and case["expectedOutcome"] != "insufficient_evidence":
        if context_service is None and rows:
            from ...services.evidence.context import EvidenceContextService
            context_service = EvidenceContextService()
        result["contextExpansion"] = expand_context(
            rows, spans, scope_id=scope_id, service=context_service,
            anchors=context_anchors, window=context_window,
        )
    if not detailed:
        return result
    labels = passage_judgments(case, rows)
    result["retrievedTopK"] = [
        {**item, "rank": rank, **label, **answer_coverage(str(item.get("text") or ""), spans)}
        for rank, (item, label) in enumerate(zip(rows, labels), 1)
    ]
    # Include the configured cutoff for nonstandard limits such as K=2.
    cutoffs = sorted({k for k in (1, 3, 5, 10, limit) if k <= limit})
    result["metricsByK"] = {str(k): evaluate_metrics(case, rows, k) for k in cutoffs}
    final = result["metricsByK"][str(limit)]
    result.update(
        returnedCount=len(rows),
        firstCompleteAnswerRank=final["firstCompleteAnswerRank"],
        firstFullAnswerRank=next(
            (item["rank"] for item in result["retrievedTopK"] if item["answerCoverage"] == "full"), None
        ),
        answerReciprocalRank=final["answerReciprocalRankAtK"]["score"],
    )
    return result


def _required_text(case: dict[str, Any], field: str, index: int) -> str:
    value = str(case.get(field) or "").strip()
    if not value:
        raise ValueError(f"Evidence RAG case {index} must define {field}.")
    return value


def _contains_placeholder(value: Any) -> bool:
    if isinstance(value, str):
        return bool(PLACEHOLDER_PATTERN.search(value))
    if isinstance(value, dict):
        return any(_contains_placeholder(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_placeholder(item) for item in value)
    return False

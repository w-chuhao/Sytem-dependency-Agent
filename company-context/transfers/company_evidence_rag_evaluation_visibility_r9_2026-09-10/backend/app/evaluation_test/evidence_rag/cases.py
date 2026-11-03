"""Load, validate, and score user-authored uploaded-evidence RAG cases."""

from __future__ import annotations

import json
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any


OUTCOMES = {"answer", "answer_with_graph_context", "insufficient_evidence"}
PLACEHOLDER_PATTERN = re.compile(r"<[^>]+>")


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
        _required_text(case, "question", index)
        outcome = _required_text(case, "expectedOutcome", index)
        if outcome not in OUTCOMES:
            raise ValueError(f"Evidence RAG case {case_id} has unsupported expectedOutcome: {outcome}")

        for field in ("systemIds", "expectedSourceIds", "expectedChunkIds", "expectedAnswerSpans", "expectedCitations"):
            if not isinstance(case.get(field), list):
                raise ValueError(f"Evidence RAG case {case_id} must define {field} as a list.")
        if not isinstance(case.get("filters"), dict):
            raise ValueError(f"Evidence RAG case {case_id} must define filters as an object.")
        if not isinstance(case.get("conversationHistory"), list):
            raise ValueError(f"Evidence RAG case {case_id} must define conversationHistory as a list.")

        if outcome == "insufficient_evidence":
            for field in ("expectedSourceIds", "expectedChunkIds", "expectedAnswerSpans", "expectedCitations"):
                if case[field]:
                    raise ValueError(f"Insufficient-evidence case {case_id} must leave {field} empty.")
        elif not case["expectedAnswerSpans"]:
            raise ValueError(f"Answer case {case_id} must define at least one expectedAnswerSpans value.")

        for citation in case["expectedCitations"]:
            if not isinstance(citation, dict) or not str(citation.get("sourceId") or "").strip() or not str(citation.get("chunkId") or "").strip():
                raise ValueError(f"Evidence RAG case {case_id} has an invalid expected citation.")


def evaluate_case(retrieval_service: Any, case: dict[str, Any], *, scope_id: str, limit: int = 10) -> dict[str, Any]:
    """Run one evidence-only case and return explicit diagnostics for a report."""
    configured_system_ids = [str(item).strip() for item in case.get("systemIds") or [] if str(item).strip()]
    results = retrieval_service.search(
        query=case["question"],
        scope_id=scope_id,
        system_ids=configured_system_ids,
        limit=limit,
    )
    results = results if isinstance(results, list) else []
    returned_sources = {str(item.get("sourceId") or "") for item in results if isinstance(item, dict)}
    returned_chunks = {str(item.get("chunkId") or "") for item in results if isinstance(item, dict)}
    returned_system_ids = sorted({
        str(system_id)
        for item in results
        if isinstance(item, dict)
        for system_id in item.get("systemIds") or []
        if str(system_id).strip()
    })
    expected_outcome = case["expectedOutcome"]

    if expected_outcome == "insufficient_evidence":
        passed = not results
        return {
            **_base_result(case, configured_system_ids),
            "passed": passed,
            "reason": "" if passed else "Expected insufficient evidence but retrieval returned results.",
            "returnedSourceIds": sorted(returned_sources),
            "returnedChunkIds": sorted(returned_chunks),
            "returnedSystemIds": returned_system_ids,
            "resultCount": len(results),
            "retrievedEvidence": _retrieved_evidence(results),
            "retrievalDiagnostics": _retrieval_diagnostics(results),
        }

    expected_sources = {str(value) for value in case["expectedSourceIds"]}
    source_assertion_provided = bool(expected_sources)
    expected_chunks = {str(value) for value in case.get("expectedChunkIds") or []}
    missing_sources = sorted(expected_sources - returned_sources)
    missing_chunks = sorted(expected_chunks - returned_chunks)
    result_text = _normalize_text(
        "\n".join(str(item.get("text") or "") for item in results if isinstance(item, dict))
    )
    span_diagnostics = _answer_span_diagnostics(case["expectedAnswerSpans"], results, result_text)
    missing_spans = [item["expectedSpan"] for item in span_diagnostics if not item["matched"]]
    returned_citations = {
        (str(item.get("sourceId") or ""), str(item.get("chunkId") or ""))
        for item in results
        if isinstance(item, dict)
    }
    missing_citations = [
        {"sourceId": str(item["sourceId"]), "chunkId": str(item["chunkId"])}
        for item in case.get("expectedCitations") or []
        if (str(item["sourceId"]), str(item["chunkId"])) not in returned_citations
    ]
    system_filter_diagnosis = _system_filter_diagnosis(
        retrieval_service,
        case,
        scope_id=scope_id,
        limit=limit,
        configured_system_ids=configured_system_ids,
        results=results,
        expected_sources=expected_sources,
    )
    passed = not any((missing_sources, missing_chunks, missing_spans, missing_citations))
    reasons = []
    if missing_sources:
        reasons.append(f"Missing sources: {', '.join(missing_sources)}")
    if missing_chunks:
        reasons.append(f"Missing chunks: {', '.join(missing_chunks)}")
    if missing_spans:
        reasons.append(f"Missing answer spans: {', '.join(missing_spans)}")
    if missing_citations:
        reasons.append("Missing expected citations.")
    if system_filter_diagnosis:
        reasons.append(system_filter_diagnosis["message"])
    return {
        **_base_result(case, configured_system_ids),
        "passed": passed,
        "reason": "; ".join(reasons),
        "returnedSourceIds": sorted(returned_sources),
        "returnedChunkIds": sorted(returned_chunks),
        "returnedSystemIds": returned_system_ids,
        "resultCount": len(results),
        "retrievedEvidence": _retrieved_evidence(results),
        "retrievalDiagnostics": _retrieval_diagnostics(results),
        "missingSourceIds": missing_sources,
        "sourceAssertionProvided": source_assertion_provided,
        "missingAnswerSpans": missing_spans,
        "expectedAnswerSpanCount": len(case["expectedAnswerSpans"]),
        "matchedAnswerSpanCount": len(case["expectedAnswerSpans"]) - len(missing_spans),
        "answerSpanDiagnostics": span_diagnostics,
        "systemFilterDiagnosis": system_filter_diagnosis,
    }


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


def _retrieval_diagnostics(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep compact ranking diagnostics in benchmark reports without copying full evidence twice."""
    return [
        {
            "chunkId": str(item.get("chunkId") or ""),
            "sourceId": str(item.get("sourceId") or ""),
            "chunkType": str(item.get("chunkType") or "content"),
            "section": str(item.get("section") or ""),
            "semanticScore": item.get("semanticScore"),
            "lexicalScore": item.get("lexicalScore"),
            "hybridScore": item.get("hybridScore"),
            "ranking": item.get("retrievalDiagnostics") or {},
        }
        for item in results
        if isinstance(item, dict)
    ]


def _retrieved_evidence(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Preserve exactly what retrieval returned for private before/after inspection."""
    evidence = []
    for rank, item in enumerate(results, start=1):
        if not isinstance(item, dict):
            continue
        evidence.append({
            "rank": rank,
            "sourceId": str(item.get("sourceId") or ""),
            "chunkId": str(item.get("chunkId") or ""),
            "citation": str(item.get("citation") or ""),
            "filename": str(item.get("filename") or ""),
            "section": str(item.get("section") or ""),
            "chunkType": str(item.get("chunkType") or "content"),
            "pageNumbers": item.get("pageNumbers") or [],
            "tableNumbers": item.get("tableNumbers") or [],
            "systemIds": item.get("systemIds") or [],
            "semanticScore": item.get("semanticScore"),
            "lexicalScore": item.get("lexicalScore"),
            "hybridScore": item.get("hybridScore"),
            "ranking": item.get("retrievalDiagnostics") or {},
            "text": str(item.get("text") or ""),
        })
    return evidence


def _normalize_text(value: Any) -> str:
    """Make evidence-span matching robust to extraction whitespace changes."""
    return " ".join(str(value or "").casefold().split())


def _answer_span_diagnostics(
    expected_spans: list[Any], results: list[dict[str, Any]], result_text: str
) -> list[dict[str, Any]]:
    """Show the closest retrieved evidence when an expected answer span is absent."""
    result_texts = [str(item.get("text") or "") for item in results if isinstance(item, dict)]
    diagnostics = []
    for span in expected_spans:
        expected_span = str(span)
        normalized_span = _normalize_text(expected_span)
        closest_text = max(
            result_texts,
            key=lambda text: SequenceMatcher(None, normalized_span, _normalize_text(text)).ratio(),
            default="",
        )
        similarity = SequenceMatcher(None, normalized_span, _normalize_text(closest_text)).ratio()
        diagnostics.append({
            "expectedSpan": expected_span,
            "matched": normalized_span in result_text,
            "closestSimilarity": round(similarity, 4),
            "closestRetrievedExcerpt": _excerpt(closest_text),
        })
    return diagnostics


def _excerpt(value: str, limit: int = 500) -> str:
    """Keep a case report readable while preserving the evidence most relevant to a miss."""
    normalized = " ".join(value.split())
    return normalized if len(normalized) <= limit else normalized[: limit - 1] + "…"


def _base_result(case: dict[str, Any], system_ids: list[str]) -> dict[str, Any]:
    """Keep benchmark configuration visible in every result row."""
    return {
        "caseId": case["caseId"],
        "question": case["question"],
        "retrievalQuery": case["question"],
        "expectedOutcome": case["expectedOutcome"],
        "configuredSystemIds": system_ids,
        "ignoredFilters": case.get("filters") or {},
        "generation": {
            "status": "not_run",
            "reason": "This is a retrieval-only evaluation; no answer-generation model call was made.",
        },
    }


def _system_filter_diagnosis(
    retrieval_service: Any,
    case: dict[str, Any],
    *,
    scope_id: str,
    limit: int,
    configured_system_ids: list[str],
    results: list[dict[str, Any]],
    expected_sources: set[str],
) -> dict[str, Any] | None:
    """Explain a likely source-to-system association mismatch without changing scoring."""
    if results or not configured_system_ids:
        return None

    unfiltered_results = retrieval_service.search(
        query=case["question"],
        scope_id=scope_id,
        system_ids=[],
        limit=limit,
    )
    unfiltered_results = unfiltered_results if isinstance(unfiltered_results, list) else []
    unfiltered_sources = {
        str(item.get("sourceId") or "")
        for item in unfiltered_results
        if isinstance(item, dict)
    }
    matching_sources = sorted(expected_sources & unfiltered_sources)
    if not matching_sources:
        return {
            "message": "No result with the requested system filter; the expected source was also not returned without it.",
            "unfilteredExpectedSourceIds": [],
        }
    matching_system_ids = sorted({
        str(system_id)
        for item in unfiltered_results
        if isinstance(item, dict) and str(item.get("sourceId") or "") in matching_sources
        for system_id in item.get("systemIds") or []
    })
    return {
        "message": "The expected source is retrievable without system filtering. Confirm that the source is associated with every configured system ID.",
        "unfilteredExpectedSourceIds": matching_sources,
        "sourceSystemIds": matching_system_ids,
    }

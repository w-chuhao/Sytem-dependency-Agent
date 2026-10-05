"""Load, validate, and score user-authored uploaded-evidence RAG cases."""

from __future__ import annotations

import json
import re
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
        else:
            for field in ("expectedSourceIds", "expectedAnswerSpans"):
                if not case[field]:
                    raise ValueError(f"Answer case {case_id} must define at least one {field} value.")

        for citation in case["expectedCitations"]:
            if not isinstance(citation, dict) or not str(citation.get("sourceId") or "").strip() or not str(citation.get("chunkId") or "").strip():
                raise ValueError(f"Evidence RAG case {case_id} has an invalid expected citation.")


def evaluate_case(retrieval_service: Any, case: dict[str, Any], *, scope_id: str, limit: int = 10) -> dict[str, Any]:
    """Run one evidence-only case and return explicit diagnostics for a report."""
    results = retrieval_service.search(
        query=case["question"],
        scope_id=scope_id,
        system_ids=case.get("systemIds") or [],
        limit=limit,
    )
    results = results if isinstance(results, list) else []
    returned_sources = {str(item.get("sourceId") or "") for item in results if isinstance(item, dict)}
    returned_chunks = {str(item.get("chunkId") or "") for item in results if isinstance(item, dict)}
    expected_outcome = case["expectedOutcome"]

    if expected_outcome == "insufficient_evidence":
        passed = not results
        return {
            "caseId": case["caseId"],
            "passed": passed,
            "reason": "" if passed else "Expected insufficient evidence but retrieval returned results.",
            "returnedSourceIds": sorted(returned_sources),
            "returnedChunkIds": sorted(returned_chunks),
            "resultCount": len(results),
        }

    expected_sources = {str(value) for value in case["expectedSourceIds"]}
    expected_chunks = {str(value) for value in case.get("expectedChunkIds") or []}
    missing_sources = sorted(expected_sources - returned_sources)
    missing_chunks = sorted(expected_chunks - returned_chunks)
    result_text = "\n".join(str(item.get("text") or "") for item in results if isinstance(item, dict)).casefold()
    missing_spans = [
        str(span)
        for span in case["expectedAnswerSpans"]
        if str(span).casefold() not in result_text
    ]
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
    return {
        "caseId": case["caseId"],
        "passed": passed,
        "reason": "; ".join(reasons),
        "returnedSourceIds": sorted(returned_sources),
        "returnedChunkIds": sorted(returned_chunks),
        "resultCount": len(results),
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

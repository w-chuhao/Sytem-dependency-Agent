"""Load, validate, and score user-authored uploaded-evidence RAG cases."""

from __future__ import annotations

import json
import re
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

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


class DocumentOnlyAnswerGenerator:
    """Generate a cited answer from one retrieved evidence chunk and no graph data."""

    def __init__(self, model_client: Any | None = None):
        if model_client is None:
            try:
                from ...services.ai_model import AITextClient
            except ImportError:  # Repository-root pytest imports backend.app.
                from backend.app.services.ai_model import AITextClient
            model_client = AITextClient()
        self.model_client = model_client

    def generate(self, question: str, evidence: dict[str, Any] | None) -> str:
        """Use the configured application model with explicit document-only grounding."""
        citation = str((evidence or {}).get("citation") or "").strip()
        text = str((evidence or {}).get("text") or "").strip()
        prompt = "\n".join([
            "You answer uploaded-document questions for an operations application.",
            "Use only the retrieved evidence below. Do not use graph dependencies, memory,",
            "outside knowledge, or unstated assumptions. Do not claim an action occurred.",
            "Give a concise direct answer. If evidence is absent or does not answer the",
            "question, say that the uploaded evidence does not contain the answer.",
            "When evidence is used, cite its citation label exactly in parentheses.",
            "",
            f"User question: {question}",
            f"Citation label: {citation or '[no evidence retrieved]'}",
            "Retrieved evidence:",
            text or "[no evidence retrieved]",
        ])
        return self.model_client.generate_text(prompt, "document-only evidence RAG evaluation")


def evaluate_case(
    retrieval_service: Any,
    case: dict[str, Any],
    *,
    scope_id: str,
    answer_generator: Any | None = None,
    limit: int = 5,
) -> dict[str, Any]:
    """Evaluate top-K retrieval while generating an answer from Rank 1 only."""
    validate_relevance_judgments(case)
    limit = max(1, min(20, int(limit)))
    configured_system_ids = [str(item).strip() for item in case.get("systemIds") or [] if str(item).strip()]
    retrieval_query = _retrieval_query(case)
    configured_filters = {
        str(key): str(value)
        for key, value in (case.get("filters") or {}).items()
        if str(value or "").strip()
    }
    results = retrieval_service.search(
        query=retrieval_query,
        scope_id=scope_id,
        system_ids=configured_system_ids,
        filters=configured_filters,
        limit=limit,
    )
    results = (results if isinstance(results, list) else [])[: max(1, int(limit))]
    rank_one_results = results[:1]
    generation = _generate_answer(answer_generator, case["question"], rank_one_results[0] if rank_one_results else None)
    returned_sources = {str(item.get("sourceId") or "") for item in rank_one_results if isinstance(item, dict)}
    returned_chunks = {str(item.get("chunkId") or "") for item in rank_one_results if isinstance(item, dict)}
    returned_system_ids = sorted({
        str(system_id)
        for item in rank_one_results
        if isinstance(item, dict)
        for system_id in item.get("systemIds") or []
        if str(system_id).strip()
    })
    expected_outcome = case["expectedOutcome"]
    evaluation_details = {
        "retrievalLimit": limit,
        "generationMode": generation["mode"],
        "metrics": evaluate_metrics(case, results, generation, limit),
        "passageJudgments": passage_judgments(case, results),
    }

    if expected_outcome == "insufficient_evidence":
        retrieval_passed = not results
        generation_passed = generation["status"] == "ok" and _is_insufficient_evidence_answer(generation["answer"])
        passed = retrieval_passed and generation_passed
        return {
            **_base_result(case, configured_system_ids, retrieval_query, configured_filters),
            **evaluation_details,
            "passed": passed,
            "reason": _insufficient_evidence_reason(results, generation),
            "returnedSourceIds": sorted(returned_sources),
            "returnedChunkIds": sorted(returned_chunks),
            "returnedSystemIds": returned_system_ids,
            "resultCount": len(rank_one_results),
            "retrievalCandidateCount": len(results),
            "retrievedEvidence": _retrieved_evidence(results),
            "retrievalDiagnostics": _retrieval_diagnostics(results),
            "retrievalPassed": retrieval_passed,
            "generation": generation,
            "generationPassed": generation_passed,
        }

    expected_sources = {str(value) for value in case["expectedSourceIds"]}
    source_assertion_provided = bool(expected_sources)
    expected_chunks = {str(value) for value in case.get("expectedChunkIds") or []}
    missing_sources = sorted(expected_sources - returned_sources)
    missing_chunks = sorted(expected_chunks - returned_chunks)
    result_text = _normalize_text(
        "\n".join(str(item.get("text") or "") for item in rank_one_results if isinstance(item, dict))
    )
    retrieved_span_diagnostics = _answer_span_diagnostics(case["expectedAnswerSpans"], rank_one_results, result_text)
    generated_span_diagnostics = _text_span_diagnostics(case["expectedAnswerSpans"], generation.get("answer") or "")
    missing_spans = [item["expectedSpan"] for item in generated_span_diagnostics if not item["matched"]]
    returned_citations = {
        (str(item.get("sourceId") or ""), str(item.get("chunkId") or ""))
        for item in rank_one_results
        if isinstance(item, dict)
    }
    missing_citations = [
        {"sourceId": str(item["sourceId"]), "chunkId": str(item["chunkId"])}
        for item in case.get("expectedCitations") or []
        if (str(item["sourceId"]), str(item["chunkId"])) not in returned_citations
    ]
    # Keep strict scoring and generation tied to Rank 1. Lower ranks are
    # diagnostics only and must not turn a Rank-1 miss into a passing case.
    system_filter_diagnosis = None
    retrieval_passed = not any((missing_sources, missing_chunks, missing_citations))
    generation_passed = generation["status"] == "ok" and not missing_spans
    passed = retrieval_passed and generation_passed
    reasons = []
    if missing_sources:
        reasons.append(f"Missing sources: {', '.join(missing_sources)}")
    if missing_chunks:
        reasons.append(f"Missing chunks: {', '.join(missing_chunks)}")
    if missing_spans:
        reasons.append(f"Generated answer is missing expected spans: {', '.join(missing_spans)}")
    if missing_citations:
        reasons.append("Missing expected citations.")
    if system_filter_diagnosis:
        reasons.append(system_filter_diagnosis["message"])
    if generation["status"] != "ok":
        reasons.append(f"Answer generation failed: {generation['error']}")
    return {
        **_base_result(case, configured_system_ids, retrieval_query, configured_filters),
        **evaluation_details,
        "passed": passed,
        "reason": "; ".join(reasons),
        "returnedSourceIds": sorted(returned_sources),
        "returnedChunkIds": sorted(returned_chunks),
        "returnedSystemIds": returned_system_ids,
        "resultCount": len(rank_one_results),
        "retrievalCandidateCount": len(results),
        "retrievedEvidence": _retrieved_evidence(results),
        "retrievalDiagnostics": _retrieval_diagnostics(results),
        "retrievalPassed": retrieval_passed,
        "generation": generation,
        "generationPassed": generation_passed,
        "missingSourceIds": missing_sources,
        "sourceAssertionProvided": source_assertion_provided,
        "missingAnswerSpans": missing_spans,
        "expectedAnswerSpanCount": len(case["expectedAnswerSpans"]),
        "matchedAnswerSpanCount": len(case["expectedAnswerSpans"]) - len(missing_spans),
        "answerSpanDiagnostics": generated_span_diagnostics,
        "retrievedAnswerSpanDiagnostics": retrieved_span_diagnostics,
        "systemFilterDiagnosis": system_filter_diagnosis,
        **_source_ranking(expected_sources, results),
    }


def summarize_retrieval_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize source-labelled top-K ranking without changing Rank-1 pass/fail."""
    labelled = [
        result for result in results
        if result.get("expectedOutcome") != "insufficient_evidence" and result.get("sourceAssertionProvided")
    ]
    return {
        "sourceLabeledAnswerCaseCount": len(labelled),
        "answerSourceRecallAt1": _metric_ratio(sum(bool(item.get("sourceHitAt1")) for item in labelled), len(labelled)),
        "answerSourceRecallAt3": _metric_ratio(sum(bool(item.get("sourceHitAt3")) for item in labelled), len(labelled)),
        "answerSourceRecallAt5": _metric_ratio(sum(bool(item.get("sourceHitAt5")) for item in labelled), len(labelled)),
        "meanReciprocalRank": _metric_ratio(
            sum(float(item.get("reciprocalRank") or 0.0) for item in labelled), len(labelled)
        ),
    }


def _retrieval_query(case: dict[str, Any]) -> str:
    """Prefer the reviewed standalone query while preserving the original question for generation."""
    return str(case.get("standaloneRetrievalQuery") or case["question"]).strip()


def _source_ranking(expected_sources: set[str], results: list[dict[str, Any]]) -> dict[str, Any]:
    if not expected_sources:
        return {
            "expectedSourceRank": None,
            "sourceHitAt1": None,
            "sourceHitAt3": None,
            "sourceHitAt5": None,
            "reciprocalRank": None,
        }
    rank = next(
        (
            index for index, item in enumerate(results, start=1)
            if isinstance(item, dict) and str(item.get("sourceId") or "") in expected_sources
        ),
        None,
    )
    return {
        "expectedSourceRank": rank,
        "sourceHitAt1": rank is not None and rank <= 1,
        "sourceHitAt3": rank is not None and rank <= 3,
        "sourceHitAt5": rank is not None and rank <= 5,
        "reciprocalRank": round(1 / rank, 4) if rank else 0.0,
    }


def _metric_ratio(numerator: float, denominator: int) -> float | None:
    return round(numerator / denominator, 4) if denominator else None


def _required_text(case: dict[str, Any], field: str, index: int) -> str:
    value = str(case.get(field) or "").strip()
    if not value:
        raise ValueError(f"Evidence RAG case {index} must define {field}.")
    return value


def _generate_answer(answer_generator: Any | None, question: str, evidence: dict[str, Any] | None) -> dict[str, str]:
    """Capture provider errors; retain compatibility for callers not yet passing a generator."""
    if answer_generator is None:
        text = str((evidence or {}).get("text") or "").strip()
        answer = text or "The uploaded evidence does not contain the answer."
        return {"status": "ok", "answer": answer, "error": "", "mode": "compatibility_fallback"}
    try:
        answer = str(answer_generator.generate(question, evidence) or "").strip()
    except Exception as error:
        return {"status": "failed", "answer": "", "error": str(error) or "Unknown model error.", "mode": "model"}
    if not answer:
        return {"status": "failed", "answer": "", "error": "The model returned an empty answer.", "mode": "model"}
    return {"status": "ok", "answer": answer, "error": "", "mode": "model"}


def _is_insufficient_evidence_answer(answer: str) -> bool:
    """Require an explicit abstention when the top-one search finds no evidence."""
    normalized = _normalize_text(answer)
    return any(phrase in normalized for phrase in (
        "does not contain the answer", "do not have enough evidence", "insufficient evidence",
        "could not find", "cannot find", "no matching evidence",
    ))


def _insufficient_evidence_reason(results: list[dict[str, Any]], generation: dict[str, str]) -> str:
    if results:
        return "Expected insufficient evidence but retrieval returned a result."
    if generation["status"] != "ok":
        return f"Answer generation failed: {generation['error']}"
    if not _is_insufficient_evidence_answer(generation["answer"]):
        return "Retrieved no evidence, but the generated answer did not clearly abstain."
    return ""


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
    """Record whether expected facts are present in the single retrieved chunk."""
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


def _text_span_diagnostics(expected_spans: list[Any], text: str) -> list[dict[str, Any]]:
    """Evaluate expected answer phrases against the actual generated answer."""
    normalized_text = _normalize_text(text)
    return [
        {
            "expectedSpan": str(span),
            "matched": _normalize_text(span) in normalized_text,
            "closestSimilarity": round(SequenceMatcher(None, _normalize_text(span), normalized_text).ratio(), 4),
            "closestGeneratedExcerpt": _excerpt(text),
        }
        for span in expected_spans
    ]


def _excerpt(value: str, limit: int = 500) -> str:
    """Keep a case report readable while preserving the evidence most relevant to a miss."""
    normalized = " ".join(value.split())
    return normalized if len(normalized) <= limit else normalized[: limit - 1] + "…"


def _base_result(
    case: dict[str, Any],
    system_ids: list[str],
    retrieval_query: str,
    filters: dict[str, str],
) -> dict[str, Any]:
    """Keep benchmark configuration visible in every result row."""
    return {
        "caseId": case["caseId"],
        "question": case["question"],
        "retrievalQuery": retrieval_query,
        "expectedOutcome": case["expectedOutcome"],
        "configuredSystemIds": system_ids,
        "appliedFilters": filters,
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

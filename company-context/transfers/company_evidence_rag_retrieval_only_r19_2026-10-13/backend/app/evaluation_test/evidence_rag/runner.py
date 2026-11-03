"""CLI and report rendering for the retrieval-only uploaded-evidence benchmark."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .cases import evaluate_case, load_cases
from .diagnostics import unique_phrase_indices
from .metrics import summarize_metrics


DEFAULT_CASES_PATH = Path(__file__).with_name("evaluation_cases.json")
DEFAULT_SCOPE_ID = "default-team"
METRIC_LABELS = {
    "sourceHit": "Source Hit", "precision": "Precision",
    "passageMRR": "Passage MRR", "literalPhraseCoverage": "Literal phrase coverage",
}


def _create_retrieval_service() -> Any:
    """Use the existing search algorithm without EvidenceService's text/ingestion clients."""
    from ...core.config import get_settings
    from ...repositories.evidence_repository import EvidenceRepository
    from ...services.ai_model import AIEmbeddingClient
    from ...services.evidence.retrieval import EvidenceRetrievalService

    settings = get_settings()
    return EvidenceRetrievalService(
        EvidenceRepository(), AIEmbeddingClient(),
        default_limit=settings.evidence_retrieval_default_limit,
        embedding_dimensions=settings.ai_embedding_dimensions,
    )


def run_evaluation(
    *, case_path: Path, scope_id: str | None = None, retrieval_limit: int = 5,
) -> dict[str, Any]:
    """Execute one search per case; operational errors propagate to the caller."""
    payload = load_cases(case_path, require_filled=True)
    limit = max(1, min(20, int(retrieval_limit)))
    resolved_scope = str(scope_id or payload.get("scopeId") or DEFAULT_SCOPE_ID).strip()
    if not resolved_scope:
        raise ValueError("Evidence evaluation scope must not be blank.")
    service = _create_retrieval_service()
    evaluated = [
        evaluate_case(service, case, scope_id=resolved_scope, limit=limit)
        for case in payload["cases"]
    ]
    return {
        "reportVersion": 19,
        "evaluationMode": "retrieval-only",
        "retrievalLimit": limit,
        "datasetName": payload.get("datasetName", ""),
        "datasetVersion": payload.get("datasetVersion", ""),
        "scopeId": resolved_scope,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "summary": summarize_results(evaluated, limit=limit),
        "results": [item for item in evaluated if item["expectedOutcome"] != "insufficient_evidence"],
        "insufficientEvidenceResults": [
            item for item in evaluated if item["expectedOutcome"] == "insufficient_evidence"
        ],
    }


def summarize_results(results: list[dict[str, Any]], *, limit: int = 5) -> dict[str, Any]:
    answer_count = sum(item["expectedOutcome"] != "insufficient_evidence" for item in results)
    return {
        "totalCases": len(results),
        "answerCaseCount": answer_count,
        "insufficientEvidenceCaseCount": len(results) - answer_count,
        "qualityMetrics": summarize_metrics(results, limit),
    }


def format_console_report(report: dict[str, Any]) -> str:
    """Show every returned passage once, with metrics and derived phrase diagnostics."""
    summary = report["summary"]
    lines = [
        f"Evidence retrieval-only benchmark v19: {summary['totalCases']} cases; "
        f"top {report['retrievalLimit']} passages",
        "Literal phrase coverage measures normalized phrase matches, not semantic correctness.",
    ]
    for k, group in summary["qualityMetrics"]["byK"].items():
        for name, metric in group.items():
            lines.append(
                f"  {METRIC_LABELS[name]}@{k}: {_format_metric(metric['score'])} "
                f"({metric['scoredCaseCount']} scored, {metric['unscoredCaseCount']} unscored)"
            )
    for heading, results in (
        ("Answerable cases", report["results"]),
        ("Insufficient-evidence inspection (excluded from metric averages)", report["insufficientEvidenceResults"]),
    ):
        if not results:
            continue
        lines.extend(["", heading])
        for result in results:
            spans = result["expectedAnswerSpans"]
            indices = unique_phrase_indices(spans)
            lines.extend([
                "", f"Case: {result['caseId']}", f"  Question: {result['question']}",
                f"  Retrieval query: {result['retrievalQuery']}",
                f"  Filters: {result['appliedFilters']}; systems: {result['configuredSystemIds']}",
                f"  References: {json.dumps(result['referenceLabels'], ensure_ascii=False)}",
                f"  Returned passages: {result['resultCount']}",
            ])
            for index, phrase in enumerate(spans):
                lines.append(f"  Expected phrase [{index}]: {phrase}")
            for k, metric in result.get("metrics", {}).get("byK", {}).items():
                lines.append(
                    f"  @{k}: Source Hit={_format_metric(metric['sourceHit'])}, "
                    f"Precision={_format_metric(metric['precision'])}, "
                    f"Passage RR={_format_metric(metric['passageReciprocalRank'])}, "
                    f"Literal phrase coverage={_format_metric(metric['literalPhraseCoverage'])}; "
                    f"relevance={metric['relevanceStatus']}"
                )
            for passage in result["retrievedTopK"]:
                matched = set(passage["matchedPhraseIndices"])
                coverage = _format_metric(len(matched) / len(indices)) if indices else "n/a"
                relevance = "unlabelled" if passage["relevant"] is None else str(passage["relevant"]).lower()
                lines.extend([
                    f"  Rank {passage['rank']}: source={passage['sourceId']}, chunk={passage['chunkId']}",
                    f"    Relevant: {relevance}; duplicate identity: {passage['duplicate']}; phrase coverage: {coverage}",
                    f"    Matched phrase indices: {passage['matchedPhraseIndices']}; "
                    f"missing: {[index for index in indices if index not in matched]}",
                    "    Scores: " + ", ".join(
                        f"{name}={_format_metric(value)}" for name, value in passage["scores"].items()
                    ),
                    f"    Citation: {passage['citation']}",
                ])
                for field in (
                    "filename", "section", "pageNumbers", "tableNumbers", "slideNumbers",
                    "systemIds", "provenance", "chunkType", "documentType", "lifecycleStatus", "sourceDate",
                ):
                    if field in passage:
                        lines.append(f"    {field}: {passage[field]}")
                lines.append(f"    Text: {passage['text']}")
    return "\n".join(lines)


def write_report(report: dict[str, Any], path: Path | None) -> Path | None:
    if path is None:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def main() -> int:
    """Return nonzero only for invalid input or execution/report-writing failures."""
    try:
        case_path = Path(os.getenv("EVIDENCE_RAG_EVALUATION_CASES") or DEFAULT_CASES_PATH)
        scope_id = os.getenv("EVIDENCE_RAG_EVALUATION_SCOPE") or None
        retrieval_limit = int(os.getenv("EVIDENCE_RAG_EVALUATION_LIMIT") or "5")
        report = run_evaluation(case_path=case_path, scope_id=scope_id, retrieval_limit=retrieval_limit)
        report_path = os.getenv("EVIDENCE_RAG_EVALUATION_REPORT", "").strip()
        write_report(report, Path(report_path) if report_path else None)
        print(format_console_report(report))
    except Exception as error:
        print(f"Evidence retrieval evaluation failed: {error}", file=sys.stderr)
        return 1
    return 0


def _format_metric(value: Any) -> str:
    return f"{value:.4f}" if isinstance(value, (float, int)) else "unscored"


if __name__ == "__main__":
    raise SystemExit(main())

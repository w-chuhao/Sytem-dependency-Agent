"""Run and report private document-retrieval benchmarks without generating answers."""

from __future__ import annotations

import json
import math
import os
import sys
from collections import Counter
from contextlib import nullcontext, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from typing import Any

from .cases import evaluate_case, load_cases
from .metrics import METRIC_NAMES, summarize_metrics
from .scoring import summarize_answer_metrics
from .expansion import compact_expansion, format_expansion, summarize_expansion, validate_policy
from .report_context import run_settings


DEFAULT_CASES_PATH = Path(__file__).with_name("evaluation_cases.json")
DEFAULT_SCOPE_ID = "default-team"


def _create_retrieval_service() -> Any:
    """Keep the company evaluator free of text and ingestion clients."""
    from .retrieval import create_document_retrieval_service
    return create_document_retrieval_service()


def run_evaluation(
    *,
    case_path: Path,
    scope_id: str | None = None,
    retrieval_limit: int = 10,
    retrieval_service: Any | None = None,
    verbose: bool = True,
    relevance_judge: Any | None = None,
    context_service: Any | None = None,
    context_anchors: int = 3,
    context_window: int = 1,
) -> dict[str, Any]:
    """Validate all cases before running one bounded evidence search per case."""
    validate_policy(context_anchors, context_window)
    payload = load_cases(case_path, require_filled=True)
    retrieval_limit = max(1, min(10, int(retrieval_limit)))
    resolved_scope = str(scope_id or payload.get("scopeId") or DEFAULT_SCOPE_ID).strip()
    if not resolved_scope:
        raise ValueError("Evaluation scope must not be blank.")
    if retrieval_service is None:
        retrieval_service = _create_retrieval_service()
    provenance = run_settings(retrieval_service, case_path, limit=retrieval_limit,
                              anchors=context_anchors, window=context_window)
    results = [
        evaluate_case(
            retrieval_service, case, scope_id=resolved_scope, limit=retrieval_limit,
            detailed=verbose, relevance_judge=relevance_judge, context_service=context_service,
            context_anchors=context_anchors, context_window=context_window,
        )
        for case in payload["cases"]
    ]
    return {
        "reportVersion": 23, "evaluationMode": "document-retrieval",
        "reportDetail": "detailed" if verbose else "compact",
        "matchMethod": "normalized_literal_phrase_match",
        "retrievalLimit": retrieval_limit,
        "runContext": provenance,
        "datasetName": payload.get("datasetName", ""),
        "datasetVersion": payload.get("datasetVersion", ""),
        "scopeId": resolved_scope, "generatedAt": datetime.now(timezone.utc).isoformat(),
        "summary": summarize_results(results) if verbose else summarize_compact_results(results),
        "results": results if verbose else [compact_result(result) for result in results],
        **({"aiJudge": relevance_judge.metadata()} if relevance_judge is not None else {}),
    }


def compact_result(result: dict[str, Any]) -> dict[str, Any]:
    """Keep hits to their first answer rank, with useful details only for misses/errors."""
    compact = {"caseId": result["caseId"]}
    if result["status"] == "error":
        return {**compact, "status": "error", "error": result["error"]}
    if result["expectedOutcome"] == "insufficient_evidence":
        return {**compact, "status": "inspection", "returnedCount": result["returnedCount"]}
    if "contextExpansion" in result:
        compact["contextExpansion"] = compact_expansion(result["contextExpansion"])
    rank = result["firstCompleteAnswerRank"]
    if rank is not None:
        return {**compact, "status": "hit", "hitRank": rank}
    return {
        **compact, "status": "miss", "checkedRanks": result["checkedRanks"],
        "missingAnswerSpans": result["missingAnswerSpans"],
    }


def summarize_compact_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize answer quality and separate reviewed/AI passage precision."""
    completed = [row for row in results if row["status"] == "completed"]
    answers = [row for row in completed if row["expectedOutcome"] != "insufficient_evidence"]
    hits = [row for row in answers if row["firstCompleteAnswerRank"] is not None]
    limit = min((row["retrievalLimit"] for row in results), default=10)
    cutoffs = sorted({k for k in (1, 3, 5, 10, limit) if k <= limit})
    return {
        "contextExpansion": summarize_expansion(results),
        "totalCases": len(results), "hitCases": len(hits),
        "missCases": len(answers) - len(hits),
        "inspectionCases": len(completed) - len(answers),
        "executionErrorCount": len(results) - len(completed),
        "hitRate": _ratio(len(hits), len(answers)),
        **summarize_answer_metrics(results, limit),
        "answerHitAtK": {
            str(k): _ratio(sum(row["firstCompleteAnswerRank"] <= k for row in hits), len(answers))
            for k in cutoffs
        },
        "backendCounts": dict(Counter(row["searchBackend"] or "unknown" for row in completed)),
        "fallbackCases": sum(row["fallbackUsed"] is True for row in completed),
    }


def format_compact_report(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        f"Document retrieval: {summary['hitCases']} hits, {summary['missCases']} misses, "
        f"{summary['executionErrorCount']} errors"
    ]
    lines.append(
        f"Hit rate={_format_metric(summary['hitRate'])}, coverage={_format_metric(summary['coverage'])}, "
        f"answer MRR={_format_metric(summary['answerMrr'])}, "
        f"reviewed precision={_format_metric(summary['reviewedPrecisionAtK']['score'])}"
    )
    if "aiPrecisionAtK" in summary:
        metric = summary["aiPrecisionAtK"]
        lines.append(f"AI-estimated precision={_format_metric(metric['score'])} "
                     f"({metric['scoredCaseCount']} scored, {metric['unscoredCaseCount']} unscored)")
    for result in report["results"]:
        status = result["status"]
        label = f"{status.upper()} {result['caseId']}"
        if status == "hit":
            lines.append(f"{label}: rank {result['hitRank']}")
        elif status == "miss":
            lines.append(f"{label}: no complete answer in {result['checkedRanks']} passages; "
                         f"missing={result['missingAnswerSpans']}")
        elif status == "error":
            lines.append(f"{label}: {result['error']}")
        else:
            lines.append(f"{label}: {result['returnedCount']} passages returned; no abstention verdict")
        if "contextExpansion" in result:
            lines.extend(format_expansion(result["contextExpansion"]))
    return "\n".join(lines)


def summarize_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Keep execution reliability and negative cases separate from retrieval quality."""
    completed = [result for result in results if result["status"] == "completed"]
    negatives = [result for result in completed if result["expectedOutcome"] == "insufficient_evidence"]
    fallback = [result["fallbackUsed"] for result in completed if result["fallbackUsed"] is not None]
    latency = sorted(result["searchLatencyMs"] for result in results)
    return {
        "contextExpansion": summarize_expansion(results),
        "totalCases": len(results), "completedCases": len(completed),
        "executionErrorCount": len(results) - len(completed),
        "answerCaseCount": sum(result["expectedOutcome"] != "insufficient_evidence" for result in completed),
        "qualityMetrics": summarize_metrics(completed),
        **summarize_answer_metrics(results, min((row["retrievalLimit"] for row in results), default=10)),
        "emptyResultRate": _ratio(sum(result["returnedCount"] == 0 for result in completed), len(completed)),
        "insufficientEvidence": {
            "caseCount": len(negatives),
            "emptyResultRate": _ratio(sum(result["returnedCount"] == 0 for result in negatives), len(negatives)),
            "note": "Retrieval inspection only; this does not measure abstention or answer correctness.",
        },
        "backendCounts": dict(Counter(result["searchBackend"] or "unknown" for result in completed)),
        "fallback": {
            "rate": _ratio(sum(fallback), len(fallback)),
            "scoredCaseCount": len(fallback), "unscoredCaseCount": len(completed) - len(fallback),
        },
        "searchLatencyMs": {
            "sampleCount": len(latency),
            "p50": round(median(latency), 3) if latency else None,
            "p95": latency[math.ceil(0.95 * len(latency)) - 1] if latency else None,
            "method": "p50_median_p95_nearest_rank",
        },
    }


def format_console_report(report: dict[str, Any]) -> str:
    """Show all returned ranks once, including text, citations, and score diagnostics."""
    if report.get("reportDetail") == "compact":
        return format_compact_report(report)
    summary = report["summary"]
    lines = [
        f"Document retrieval benchmark: {summary['completedCases']}/{summary['totalCases']} completed; "
        f"{summary['executionErrorCount']} execution errors",
        "Answer coverage is literal phrase matching, not semantic correctness.",
        f"Backends: {summary['backendCounts']}; fallback rate={_format_metric(summary['fallback']['rate'])}",
        f"Search latency ms: p50={_format_metric(summary['searchLatencyMs']['p50'])}, "
        f"p95={_format_metric(summary['searchLatencyMs']['p95'])}",
    ]
    for k, group in summary["qualityMetrics"]["byK"].items():
        lines.append(f"Metrics @{k} (macro averages):")
        for name in METRIC_NAMES:
            metric = group[name]
            lines.append(
                f"  {name}: {_format_metric(metric['score'])} "
                f"({metric['scoredCaseCount']} scored, {metric['unscoredCaseCount']} unscored)"
            )
    for result in report["results"]:
        lines.extend(["", f"{result['status'].upper()} {result['caseId']}", f"  Question: {result['question']}"])
        if result["status"] == "error":
            lines.append(f"  Error: {result['error']}")
            continue
        lines.extend([
            f"  Retrieval query: {result['retrievalQuery']}",
            f"  Systems: {result['configuredSystemIds']}; filters: {result['appliedFilters']}",
            f"  Expected phrases: {result['expectedAnswerSpans']}",
            f"  Backend: {result['searchBackend'] or 'unknown'}; fallback: {result['fallbackUsed']}; "
            f"search ms: {result['searchLatencyMs']}",
            f"  First complete-answer prefix rank: {result['firstCompleteAnswerRank']}; "
            f"first single full-answer passage: {result['firstFullAnswerRank']}",
        ])
        for k, metrics in result["metricsByK"].items():
            lines.append(
                f"  @{k}: Answer Hit={_format_metric(metrics['answerHitAtK']['score'])}, "
                f"phrase coverage={_format_metric(metrics['retrievedPhraseCoverageAtK']['score'])}, "
                f"Precision={_format_metric(metrics['precisionAtK']['score'])} "
                f"({metrics['precisionAtK']['status']})"
            )
        for item in result["retrievedTopK"]:
            lines.extend([
                f"  Rank {item['rank']}: answer={item['answerCoverage']} "
                f"({item['matchedAnswerSpanCount']}/{item['expectedAnswerSpanCount']} phrases), "
                f"source={item.get('sourceId')}, chunk={item.get('chunkId')}",
                f"    Relevant: {item['relevant']}; duplicate: {item['duplicate']}",
                f"    Scores: semantic={_format_metric(item.get('semanticScore'))}, "
                f"lexical={_format_metric(item.get('lexicalScore'))}, "
                f"hybrid={_format_metric(item.get('hybridScore'))}",
                f"    Diagnostics: {item.get('retrievalDiagnostics') or {}}",
                f"    Citation: {item.get('citation') or ''}",
                f"    Missing: {item['missingAnswerSpans']}",
                f"    Text: {item.get('text') or ''}",
            ])
        if "contextExpansion" in result:
            lines.extend(format_expansion(result["contextExpansion"]))
    return "\n".join(lines)


def write_report(report: dict[str, Any], path: Path | None) -> Path | None:
    if path is None:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return path


def main() -> int:
    """Stream clean JSON when requested; diagnostic prints stay on stderr."""
    json_stdout = os.getenv("EVIDENCE_RAG_EVALUATION_REPORT", "").strip() == "-"
    destination = sys.stdout if json_stdout else None
    with redirect_stdout(sys.stderr) if json_stdout else nullcontext():
        return _run_cli(json_output=destination)


def _run_cli(*, json_output=None) -> int:
    try:
        case_path = Path(os.getenv("EVIDENCE_RAG_EVALUATION_CASES") or DEFAULT_CASES_PATH)
        report_path_text = os.getenv("EVIDENCE_RAG_EVALUATION_REPORT", "").strip()
        report_path = Path(report_path_text) if report_path_text and report_path_text != "-" else None
        context_anchors = int(os.getenv("EVIDENCE_RAG_EVALUATION_CONTEXT_ANCHORS", "3"))
        context_window = int(os.getenv("EVIDENCE_RAG_EVALUATION_CONTEXT_WINDOW", "1"))
        validate_policy(context_anchors, context_window)
        judge = None
        if os.getenv("EVIDENCE_RAG_EVALUATION_AI_JUDGE", "").strip().lower() in {"1", "true", "yes"}:
            if json_output is not None:
                raise ValueError("JSON stdout mode requires EVIDENCE_RAG_EVALUATION_AI_JUDGE=0.")
            from .relevance.runtime import create_relevance_judge
            judge = create_relevance_judge(report_path, os.getenv("EVIDENCE_RAG_EVALUATION_JUDGE_MODEL"))
        report = run_evaluation(
            case_path=case_path,
            scope_id=os.getenv("EVIDENCE_RAG_EVALUATION_SCOPE") or None,
            retrieval_limit=int(os.getenv("EVIDENCE_RAG_EVALUATION_LIMIT") or "10"),
            verbose=os.getenv("EVIDENCE_RAG_EVALUATION_VERBOSE", "1").strip().lower() in {"1", "true", "yes"},
            relevance_judge=judge,
            context_anchors=context_anchors,
            context_window=context_window,
        )
        details_error = False
        if judge is not None:
            from .relevance.runtime import save_judge_details
            try:
                details_path = save_judge_details(judge, report_path)
                report["aiJudge"]["detailsFile"] = str(details_path)
            except OSError:
                details_error = True
                report["aiJudge"]["detailsWriteError"] = True
                print("ERROR: could not save private AI judge details.", file=sys.stderr)
        if json_output is not None:
            print(json.dumps(report, indent=2), file=json_output)
        else:
            write_report(report, report_path)
            if not report_path:
                print(format_console_report(report))
        for result in report["results"]:
            if result["status"] == "error":
                print(f"ERROR {result['caseId']}: {result['error']}", file=sys.stderr)
        context_errors = report["summary"].get("contextExpansion", {}).get("executionErrorCount", 0)
        if context_errors:
            print(f"ERROR: {context_errors} context expansion steps failed; initial retrieval scores preserved.", file=sys.stderr)
        judge_errors = judge is not None and (judge.error_count or judge.cache_errors)
        if judge_errors:
            print("ERROR: AI judging or cache persistence failed; inspect AI judge diagnostics.", file=sys.stderr)
        return 1 if report["summary"]["executionErrorCount"] or context_errors or judge_errors or details_error else 0
    except Exception as error:
        print(f"Evidence retrieval evaluation failed: {error}", file=sys.stderr)
        return 1


def _ratio(numerator: float, denominator: int) -> float | None:
    return round(numerator / denominator, 4) if denominator else None


def _format_metric(value: Any) -> str:
    return f"{value:.3f}" if isinstance(value, (float, int)) else "n/a"


if __name__ == "__main__":
    raise SystemExit(main())

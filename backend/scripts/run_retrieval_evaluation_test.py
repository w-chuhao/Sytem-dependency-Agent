"""Run the live 100-case long-term-memory retrieval benchmark.

Run from the backend directory:
    python -m scripts.run_retrieval_evaluation_test --dry-run
    python -m scripts.run_retrieval_evaluation_test
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.core.config import get_settings
from app.evaluation_test.retrieval.database import RetrievalEvaluationDatabase
from app.evaluation_test.retrieval.fixtures import build_retrieval_fixture, validate_retrieval_fixture
from app.evaluation_test.retrieval.metrics import build_retrieval_report
from app.evaluation_test.retrieval.scoped_service import ScopedLongTermMemoryService
from app.services.ai_agent import LangGraphInvestigationAgentRunner
from app.services.ai_model import GeminiEmbeddingClient, GeminiTextClient
from app.services.memory.long_term import LongTermMemoryRecallVerifier, LongTermMemoryService


BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_OUTPUT_DIR = REPO_ROOT / "outputs" / "retrieval-evaluation"
EVALUATION_USER_ID = "retrieval-evaluation"


class EvaluationGraphService:
    """Small deterministic graph surface used by the LangGraph smoke subset."""

    def __init__(self, system_ids: list[str]):
        self.system_ids = sorted(set(system_ids))

    def list_systems(self) -> list[str]:
        return self.system_ids

    def list_system_candidates(self, query: str, limit: int = 40) -> list[str]:
        normalized = str(query or "").casefold()
        return [item for item in self.system_ids if normalized in item.casefold()][:limit]

    def get_system_by_id(self, system_id: str) -> dict[str, Any] | None:
        return {"systemId": system_id, "systemType": "evaluation"} if system_id in self.system_ids else None

    def list_affected_systems(self, system_id: str) -> list[str]:
        return []

    def list_root_causes(self, system_id: str) -> list[dict[str, Any]]:
        return []

    def get_downstream_graph(self, system_id: str) -> dict[str, Any]:
        return {"nodes": [{"systemId": system_id}], "edges": []}

    def get_full_graph(self) -> dict[str, Any]:
        return {"nodes": [{"systemId": item} for item in self.system_ids], "edges": []}

    def list_system_types(self) -> list[str]:
        return ["evaluation"]

    def list_protocols(self) -> list[str]:
        return []

    def list_edges_by_protocol(self, _protocol: str) -> list[dict[str, Any]]:
        return []

    def list_systems_by_type(self, _system_type: str) -> list[str]:
        return self.system_ids

    def group_systems_by_type(self, system_ids: list[str]) -> dict[str, Any]:
        return {"groups": [{"value": "evaluation", "systemIds": system_ids}], "count": len(system_ids)}

    group_systems_by_tier = group_systems_by_type
    group_systems_by_component_kind = group_systems_by_type
    group_systems_by_owner_domain = group_systems_by_type

    def query_dependency_graph(self, query: dict[str, Any]) -> dict[str, Any]:
        system_id = str(query.get("startSystemId") or "")
        return {"nodes": [{"systemId": system_id}] if system_id else [], "edges": []}


class EvaluationResolver:
    """Resolve fixture identifiers without reaching the production Neo4j database."""

    def __init__(self, system_ids: list[str]):
        self.system_ids = set(system_ids)

    def resolve(self, _question: str, raw_system_id: str) -> dict[str, Any]:
        normalized = str(raw_system_id or "").strip()
        if normalized in self.system_ids:
            return {
                "status": "resolved",
                "resolvedSystemId": normalized,
                "candidates": [],
                "matchReason": "Exact evaluation fixture match",
            }
        return {
            "status": "not_found",
            "message": f"Evaluation system '{normalized}' was not found.",
            "resolvedSystemId": None,
            "closestSystemId": None,
            "candidates": [],
        }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the live long-term-memory retrieval benchmark.")
    parser.add_argument("--dry-run", action="store_true", help="Validate prerequisites without writes or Gemini calls.")
    parser.add_argument(
        "--workflow-smoke-count",
        type=int,
        default=5,
        help="Number of cases to run through LangGraph (default: 5; maximum: 100).",
    )
    parser.add_argument(
        "--model-max-retries",
        type=int,
        default=6,
        help="Maximum retries for Gemini 429/5xx responses (default: 6).",
    )
    parser.add_argument(
        "--rate-limit-retry-delay-seconds",
        type=float,
        default=10.0,
        help="Initial exponential-backoff delay for Gemini rate limits (default: 10 seconds).",
    )
    parser.add_argument("--keep-scope", action="store_true", help="Keep the isolated evaluation rows for debugging.")
    parser.add_argument("--output-path", type=Path, help="Write the JSON report to this path.")
    return parser.parse_args(argv)


def _estimated_calls(memory_count: int, case_count: int, workflow_count: int) -> dict[str, Any]:
    return {
        "embeddingCalls": memory_count + case_count,
        "verifierCallsUpTo": case_count,
        "workflowCases": workflow_count,
        "note": "LangGraph cases add model calls and may add recall embedding/verifier calls.",
    }


def _preflight(database: RetrievalEvaluationDatabase, fixture: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    if not settings.postgres_dsn.strip():
        raise RuntimeError("POSTGRES_DSN is not configured.")
    if not settings.ai_model_api_key.strip():
        raise RuntimeError("AI_MODEL_API_KEY is not configured.")
    validate_retrieval_fixture(fixture)
    schema = database.validate_schema(settings.ai_embedding_dimensions)
    return {
        "schema": schema,
        "embeddingModel": settings.ai_embedding_model,
        "embeddingDimensions": settings.ai_embedding_dimensions,
        "verifierModel": settings.ai_verifier_model,
        "verifierEnabled": settings.long_term_memory_recall_verifier_enabled,
    }


def _embed_memories(memories: list[dict[str, Any]], embedding_client: GeminiEmbeddingClient) -> None:
    settings = get_settings()
    for index, memory in enumerate(memories, start=1):
        text = "\n".join(
            [
                f"type: {memory['memoryType']}",
                f"title: {memory['title']}",
                f"summary: {memory['summary']}",
                f"chunk: {memory['chunkText']}",
            ]
        )
        memory["embedding"] = embedding_client.embed_text(text, f"retrieval evaluation memory {index}/{len(memories)}")
        memory["embeddingModel"] = settings.ai_embedding_model


def _compact_returned(memories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "memoryId": item.get("memoryId"),
            "title": item.get("title"),
            "memoryType": item.get("memoryType"),
            "similarity": item.get("similarity"),
            "matchReason": item.get("matchReason"),
            "chunkId": item.get("chunkId"),
            "retrievalEvaluation": item.get("retrievalEvaluation"),
        }
        for item in memories
    ]


def _case_outcome(case: dict[str, Any], returned_ids: list[str], error: str) -> dict[str, Any]:
    """Build an explicit per-case pass flag and diagnostic reason."""
    if error:
        return {"passed": False, "failureReason": f"Execution error: {error}"}
    if case.get("expectedEmpty"):
        if returned_ids:
            return {
                "passed": False,
                "failureReason": f"Expected no result but received: {', '.join(returned_ids)}",
            }
        return {"passed": True, "failureReason": ""}

    expected = [str(item) for item in case.get("expectedMemoryIds") or []]
    missing = [memory_id for memory_id in expected if memory_id not in returned_ids]
    if missing:
        return {
            "passed": False,
            "failureReason": f"Expected memory IDs were not retrieved: {', '.join(missing)}",
        }
    return {"passed": True, "failureReason": ""}


def _run_direct_cases(service: ScopedLongTermMemoryService, cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results = []
    for index, case in enumerate(cases, start=1):
        started = time.perf_counter()
        error = ""
        returned: list[dict[str, Any]] = []
        try:
            returned = service.recall_memories(
                EVALUATION_USER_ID,
                case["query"],
                memory_type=case.get("memoryType") or "",
                system_ids=case.get("systemIds") or [],
                limit=5,
            )
        except Exception as exc:  # Keep the full benchmark running and report the failed case.
            error = str(exc) or type(exc).__name__
        returned_ids = [str(item.get("memoryId") or "") for item in returned]
        result = {
            **case,
            "returnedMemoryIds": returned_ids,
            "returned": _compact_returned(returned),
            "latencyMs": round((time.perf_counter() - started) * 1000, 2),
            "error": error,
            **_case_outcome(case, returned_ids, error),
        }
        results.append(result)
        if index % 25 == 0 or index == len(cases):
            print(f"[RetrievalEvaluation] completed {index}/{len(cases)} direct cases")
    return results


def _smoke_subset(cases: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    normalized_count = max(0, min(100, int(count)))
    if normalized_count == 0:
        return []
    positives = [case for case in cases if not case.get("expectedEmpty")]
    negatives = [case for case in cases if case.get("expectedEmpty")]
    negative_count = min(len(negatives), max(1, round(normalized_count * 0.2)))
    positive_count = normalized_count - negative_count
    return [*positives[:positive_count], *negatives[:negative_count]]


def _run_workflow_cases(
    service: ScopedLongTermMemoryService,
    cases: list[dict[str, Any]],
    all_system_ids: list[str],
    model_client: GeminiTextClient,
) -> list[dict[str, Any]]:
    if not cases:
        return []
    runner = LangGraphInvestigationAgentRunner(model_client=model_client)
    graph_service = EvaluationGraphService(all_system_ids)
    resolver = EvaluationResolver(all_system_ids)
    results = []
    for index, case in enumerate(cases, start=1):
        started = time.perf_counter()
        error = ""
        response: dict[str, Any] = {}
        try:
            response = runner.run(
                case["query"],
                [],
                graph_service,
                resolver,
                user_id=EVALUATION_USER_ID,
                session_id=f"retrieval-eval-smoke-{index}",
                long_term_memory_service=service,
            )
        except Exception as exc:
            error = str(exc) or type(exc).__name__
        memories = response.get("memoryReferences") if isinstance(response, dict) else []
        memories = memories if isinstance(memories, list) else []
        trace = response.get("toolTrace") if isinstance(response, dict) else []
        trace = trace if isinstance(trace, list) else []
        returned_ids = [str(item.get("memoryId") or "") for item in memories if isinstance(item, dict)]
        results.append(
            {
                **case,
                "returnedMemoryIds": returned_ids,
                "returned": _compact_returned([item for item in memories if isinstance(item, dict)]),
                "recallToolSelected": any(
                    isinstance(item, dict) and item.get("tool") == "recallLongTermMemory" for item in trace
                ),
                "toolTrace": trace,
                "status": response.get("status") if isinstance(response, dict) else None,
                "latencyMs": round((time.perf_counter() - started) * 1000, 2),
                "error": error,
                **_case_outcome(case, returned_ids, error),
            }
        )
        print(f"[RetrievalEvaluation] completed {index}/{len(cases)} LangGraph smoke cases")
    return results


def _print_summary(summary: dict[str, Any], output_path: Path) -> None:
    direct = summary["direct"]
    positive = direct["positive"]
    negative = direct["negative"]
    workflow = summary["workflow"]
    print("\nRetrieval evaluation summary")
    if direct["caseCount"] == 0:
        print("Direct cases: 0 — retrieval metrics are unavailable because execution stopped before the case loop.")
        print(f"Detailed report: {output_path}")
        return
    print(
        f"Direct cases: {direct['caseCount']} "
        f"(metric failures: {direct['failureCount']}, execution errors: {direct['errorCount']})"
    )
    print(
        "Hit Rate @1/@3/@5: "
        f"{positive['hitRateAt1']:.2%} / {positive['hitRateAt3']:.2%} / {positive['hitRateAt5']:.2%}"
    )
    print(
        f"Recall@5: {positive['recallAt5']:.2%} | Precision@5: {positive['precisionAt5']:.2%} | "
        f"MRR@5: {positive['mrrAt5']:.4f}"
    )
    print(
        f"No-result accuracy: {negative['noResultAccuracy']:.2%} | "
        f"False-positive rate: {negative['falsePositiveRate']:.2%}"
    )
    print(f"Latency p50/p95: {direct['latency']['p50Ms']:.2f} ms / {direct['latency']['p95Ms']:.2f} ms")
    print(
        f"LangGraph cases: {workflow['caseCount']} | recall-tool selection: "
        f"{workflow['recallToolSelectionRate']:.2%} | metric failures: {workflow['failureCount']} | "
        f"execution errors: {workflow['errorCount']}"
    )
    print(f"Detailed report: {output_path}")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    workflow_count = max(0, min(100, int(args.workflow_smoke_count)))
    fixture = build_retrieval_fixture()
    calls = _estimated_calls(len(fixture["memories"]), len(fixture["cases"]), workflow_count)
    print("[RetrievalEvaluation] estimated live calls:", json.dumps(calls, sort_keys=True))

    database = RetrievalEvaluationDatabase()
    try:
        preflight = _preflight(database, fixture)
    except Exception as exc:
        print(f"[RetrievalEvaluation] preflight failed: {exc}", file=sys.stderr)
        return 2
    print("[RetrievalEvaluation] preflight passed:", json.dumps(preflight, sort_keys=True))
    if args.dry_run:
        print("[RetrievalEvaluation] dry run complete; no rows were written and Gemini was not called.")
        return 0

    run_id = f"{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}-{uuid4().hex[:8]}"
    scope_id = f"retrieval-eval-{run_id}"
    output_path = args.output_path or DEFAULT_OUTPUT_DIR / f"{run_id}.json"
    output_path = output_path.resolve()
    direct_results: list[dict[str, Any]] = []
    workflow_results: list[dict[str, Any]] = []
    fatal_error = ""
    cleanup_error = ""

    try:
        max_retries = max(0, int(args.model_max_retries))
        retry_delay = max(0.5, float(args.rate_limit_retry_delay_seconds))
        embedding_client = GeminiEmbeddingClient(
            max_retries=max_retries,
            retry_delay_seconds=retry_delay,
        )
        _embed_memories(fixture["memories"], embedding_client)
        database.seed(scope_id, fixture["memories"])
        verifier_client = GeminiTextClient(
            model=get_settings().ai_verifier_model,
            max_retries=max_retries,
            retry_delay_seconds=retry_delay,
        )
        recall_verifier = LongTermMemoryRecallVerifier(
            model_client=verifier_client,
            model=get_settings().ai_verifier_model,
        )
        production_service = LongTermMemoryService(
            embedding_client=embedding_client,
            recall_verifier=recall_verifier,
        )
        scoped_service = ScopedLongTermMemoryService(production_service, scope_id)
        direct_results = _run_direct_cases(scoped_service, fixture["cases"])
        smoke_cases = _smoke_subset(fixture["cases"], workflow_count)
        system_ids = [item for memory in fixture["memories"] for item in memory.get("systemIds") or []]
        workflow_model_client = GeminiTextClient(
            max_retries=max_retries,
            retry_delay_seconds=retry_delay,
        )
        workflow_results = _run_workflow_cases(
            scoped_service,
            smoke_cases,
            system_ids,
            workflow_model_client,
        )
    except Exception as exc:
        fatal_error = str(exc) or type(exc).__name__
    finally:
        if not args.keep_scope:
            try:
                database.cleanup(scope_id)
            except Exception as exc:
                cleanup_error = str(exc) or type(exc).__name__

    summary = build_retrieval_report(direct_results, workflow_results)
    report = {
        "runId": run_id,
        "scopeId": scope_id,
        "createdAt": datetime.now(UTC).isoformat(),
        "configuration": {
            **preflight,
            "estimatedCalls": calls,
            "keepScope": bool(args.keep_scope),
            "workflowSmokeCount": workflow_count,
            "modelMaxRetries": max(0, int(args.model_max_retries)),
            "rateLimitRetryDelaySeconds": max(0.5, float(args.rate_limit_retry_delay_seconds)),
        },
        "fixture": {
            "memoryCount": len(fixture["memories"]),
            "caseCount": len(fixture["cases"]),
            "positiveCaseCount": 80,
            "negativeCaseCount": 20,
        },
        "summary": summary,
        "fatalError": fatal_error,
        "cleanupError": cleanup_error,
        "directResults": direct_results,
        "workflowResults": workflow_results,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    _print_summary(summary, output_path)

    execution_errors = summary["direct"]["errorCount"] + summary["workflow"]["errorCount"]
    if fatal_error or cleanup_error or execution_errors:
        if fatal_error:
            print(f"[RetrievalEvaluation] fatal error: {fatal_error}", file=sys.stderr)
        if cleanup_error:
            print(f"[RetrievalEvaluation] cleanup error: {cleanup_error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

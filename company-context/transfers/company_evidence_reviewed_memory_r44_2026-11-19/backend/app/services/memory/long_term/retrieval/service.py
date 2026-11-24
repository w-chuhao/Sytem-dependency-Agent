"""Orchestration for structured and semantic long-term-memory recall."""

from typing import Any

from ..admission import eligible
from ..constants import DEFAULT_MEMORY_SCOPE_ID
from ..metadata import map_memory_row, normalize_optional_metadata, normalize_string_list
from .diagnostics import RecallDiagnostics


class LongTermMemoryRecallService:
    """Retrieve, filter, verify, and map live long-term-memory candidates."""

    def __init__(self, repository: Any, pipeline_repository: Any, embedding_client: Any, evaluation_gate: Any, settings: Any):
        self.repository = repository
        self.pipeline_repository = pipeline_repository
        self.embedding_client = embedding_client
        self.evaluation_gate = evaluation_gate
        self.settings = settings

    def recall(
        self,
        query: str,
        memory_type: str = "",
        system_ids: list[str] | None = None,
        limit: int = 5,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
        symptom_labels: list[str] | None = None,
        cause_labels: list[str] | None = None,
        resolution_labels: list[str] | None = None,
        incident_class: str = "",
        dependency_path_system_ids: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        query_text = " ".join(str(query or "").split())
        normalized_type = str(memory_type or "").strip()
        normalized_system_ids = normalize_string_list(system_ids or [])
        normalized_limit = max(1, min(2, int(limit or 2)))
        filters = normalize_optional_metadata(
            {
                "symptomLabels": symptom_labels or [],
                "causeLabels": cause_labels or [],
                "resolutionLabels": resolution_labels or [],
                "incidentClass": incident_class,
                "dependencyPathSystemIds": dependency_path_system_ids or [],
            }
        )
        diagnostics = RecallDiagnostics(
            bool(getattr(self.settings, "long_term_memory_recall_debug_logging", True))
        )
        diagnostics.emit(
            "started",
            query_present=bool(query_text),
            memory_type=normalized_type,
            system_id_count=len(normalized_system_ids),
            filters=self._filter_counts(filters),
            limit=normalized_limit,
        )

        try:
            rows = self._retrieve_and_evaluate(
                query_text,
                normalized_type,
                normalized_system_ids,
                normalized_limit,
                scope_id,
                filters,
                diagnostics,
            )
            fallback_used = False
            if not rows and self._has_structured_filters(filters):
                fallback_used = True
                diagnostics.emit("legacy_fallback_started")
                rows = self._retrieve_and_evaluate(
                    query_text,
                    normalized_type,
                    normalized_system_ids,
                    normalized_limit,
                    scope_id,
                    self._empty_filters(),
                    diagnostics,
                )
        except Exception as error:
            diagnostics.fail(error)
            raise

        diagnostics.complete(len(rows), fallback_used)
        return [map_memory_row(row) for row in rows]

    def _retrieve_and_evaluate(
        self,
        query_text: str,
        memory_type: str,
        system_ids: list[str],
        limit: int,
        scope_id: str,
        filters: dict[str, Any],
        diagnostics: RecallDiagnostics,
    ) -> list[dict[str, Any]]:
        repository_filters = self._repository_filters(filters)
        if not query_text:
            rows = self.repository.list_memories(
                scope_id, memory_type, system_ids, limit, **repository_filters
            )
            rows = self._with_match_reason_many(
                rows, "system_id_match" if system_ids else "recent_active"
            )
        else:
            embedding = self.embedding_client.embed_text(query_text, "long-term memory recall")
            rows = self._search_chunks(
                scope_id,
                embedding,
                memory_type,
                system_ids,
                limit,
                query_text,
                repository_filters,
                diagnostics,
            )
            if not rows:
                raw_rows = self.repository.search_memories(
                    scope_id, embedding, memory_type, system_ids, limit, **repository_filters
                )
                rows = self.evaluation_gate.filter_candidates(raw_rows, query_text)
                diagnostics.emit(
                    "memory_candidates_filtered",
                    candidate_count=len(raw_rows),
                    retained_count=len(rows),
                    scores=self._score_summary(raw_rows),
                )
                rows = self._with_match_reason_many(rows, "semantic_memory_match")
            if system_ids:
                exact_rows = self.repository.list_memories(
                    scope_id, memory_type, system_ids, limit, **repository_filters
                )
                rows = self._merge_rows(
                    rows, self._with_match_reason_many(exact_rows, "system_id_match"), limit
                )

        rows = [row for row in rows if eligible(row)][:limit]
        verifier_decisions = []
        evaluated = self.evaluation_gate.evaluate(
            rows,
            query_text,
            memory_type,
            system_ids,
            filters,
            verifier_decisions.extend,
        )
        diagnostics.emit(
            "evaluation_completed",
            candidate_count=len(rows),
            accepted_count=len(evaluated),
            rejected_count=max(0, len(rows) - len(evaluated)),
            decisions=verifier_decisions or self._decision_summaries(evaluated),
        )
        return evaluated

    def _search_chunks(
        self,
        scope_id: str,
        embedding: list[float],
        memory_type: str,
        system_ids: list[str],
        limit: int,
        query_text: str,
        repository_filters: dict[str, Any],
        diagnostics: RecallDiagnostics,
    ) -> list[dict[str, Any]]:
        try:
            raw_rows = self.pipeline_repository.search_chunks(
                scope_id, embedding, memory_type, system_ids, limit, **repository_filters
            )
        except Exception as error:
            diagnostics.emit("chunk_search_failed", error_type=type(error).__name__)
            return []
        rows = self.evaluation_gate.filter_candidates(raw_rows, query_text)
        diagnostics.emit(
            "chunk_candidates_filtered",
            candidate_count=len(raw_rows),
            retained_count=len(rows),
            scores=self._score_summary(raw_rows),
        )
        return self._with_match_reason_many(rows, "semantic_chunk_match")

    def _repository_filters(self, filters: dict[str, Any]) -> dict[str, Any]:
        repository_filters = {}
        mappings = {
            "symptom_labels": filters.get("symptomLabels"),
            "cause_labels": filters.get("causeLabels"),
            "resolution_labels": filters.get("resolutionLabels"),
            "incident_class": filters.get("incidentClass"),
            "dependency_path_system_ids": filters.get("dependencyPathSystemIds"),
        }
        for key, value in mappings.items():
            if value:
                repository_filters[key] = value
        return repository_filters

    def _empty_filters(self) -> dict[str, Any]:
        return normalize_optional_metadata({})

    def _has_structured_filters(self, filters: dict[str, Any]) -> bool:
        return any(
            filters.get(key)
            for key in (
                "symptomLabels",
                "causeLabels",
                "resolutionLabels",
                "incidentClass",
                "dependencyPathSystemIds",
            )
        )

    def _filter_counts(self, filters: dict[str, Any]) -> dict[str, Any]:
        return {
            "symptoms": len(filters.get("symptomLabels") or []),
            "causes": len(filters.get("causeLabels") or []),
            "resolutions": len(filters.get("resolutionLabels") or []),
            "incident_class_present": bool(filters.get("incidentClass")),
            "dependency_path_ids": len(filters.get("dependencyPathSystemIds") or []),
        }

    def _score_summary(self, rows: list[dict[str, Any]]) -> dict[str, float] | None:
        scores = []
        for row in rows:
            try:
                if row.get("similarity") is not None:
                    scores.append(float(row["similarity"]))
            except (TypeError, ValueError):
                continue
        if not scores:
            return None
        return {"minimum": round(min(scores), 4), "maximum": round(max(scores), 4)}

    def _decision_summaries(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {
                "memory_id": str(row.get("id") or ""),
                "match_reason": row.get("match_reason"),
                "similarity": round(float(row["similarity"]), 4) if row.get("similarity") is not None else None,
                "status": (row.get("retrieval_evaluation") or {}).get("status"),
                "relevance": (row.get("retrieval_evaluation") or {}).get("relevance"),
            }
            for row in rows[:10]
        ]

    def _with_match_reason_many(self, rows: list[dict[str, Any]], reason: str) -> list[dict[str, Any]]:
        return [row if row.get("match_reason") else {**row, "match_reason": reason} for row in rows]

    def _merge_rows(
        self, primary_rows: list[dict[str, Any]], fallback_rows: list[dict[str, Any]], limit: int
    ) -> list[dict[str, Any]]:
        merged = []
        seen_ids = set()
        for row in [*primary_rows, *fallback_rows]:
            memory_id = str(row.get("id") or "")
            if memory_id and memory_id in seen_ids:
                continue
            if memory_id:
                seen_ids.add(memory_id)
            merged.append(row)
            if len(merged) >= limit:
                break
        return merged

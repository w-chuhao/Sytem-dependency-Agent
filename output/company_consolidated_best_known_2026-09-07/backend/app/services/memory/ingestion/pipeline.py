"""Service-layer logic for the long-term memory ingestion pipeline."""

import argparse
import re
import time
from dataclasses import dataclass
from typing import Any
from uuid import UUID, uuid4

from ....core.config import get_settings
from ....repositories.evidence_repository import EvidenceRepository
from ....repositories.ingestion_pipeline_repository import IngestionPipelineRepository
from ..long_term import (
    DEFAULT_MEMORY_SCOPE_ID,
    LongTermMemoryService,
    MAX_EMBEDDING_TEXT_LENGTH,
    MIN_LONG_TERM_MEMORY_CONFIDENCE,
)
from ..long_term.metadata import metadata_embedding_lines, normalize_optional_metadata
from .rag_evidence_verifier import RagEvidenceVerifier


PIPELINE_STAGES = [
    "ingestion",
    "processing",
    "enrichment",
    "chunking",
    "embedding",
    "indexing",
    "evaluation",
]


@dataclass(frozen=True)
class IngestionPipelineChunk:
    """Encapsulates ingestion pipeline chunk behavior."""
    text: str
    token_count: int
    metadata: dict[str, Any]


# Runs the durable ingestion lifecycle for curated long-term memory proposals.
class IngestionPipelineService:
    """Encapsulates ingestion pipeline service behavior."""
    def __init__(
        self,
        repository: IngestionPipelineRepository | None = None,
        memory_service: LongTermMemoryService | None = None,
        rag_verifier: RagEvidenceVerifier | None = None,
        evidence_repository: EvidenceRepository | None = None,
    ):
        """Internal helper for initialize the instance."""
        self.repository = repository or IngestionPipelineRepository()
        self.memory_service = memory_service or LongTermMemoryService()
        self.rag_verifier = rag_verifier or RagEvidenceVerifier()
        self.evidence_repository = evidence_repository or EvidenceRepository()
        self.settings = get_settings()
        self._secret_patterns = [
            re.compile(r"(?i)\b(api[_ -]?key|token|password|secret|credential)\s*[:=]\s*\S+"),
            re.compile(r"(?i)\b(postgresql|postgres|neo4j|mysql|mongodb)://\S+"),
            re.compile(r"(?i)\bsk-[A-Za-z0-9_-]+"),
        ]

    def enqueue_many(
        self,
        user_id: str,
        proposals: list[dict[str, Any]],
        source_session_id: str | None = None,
        source_event_ids: list[str] | None = None,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> list[dict[str, Any]]:
        """Perform enqueue many."""
        return [
            self.enqueue_proposal(user_id, proposal, source_session_id, source_event_ids or [], scope_id)
            for proposal in proposals
        ]

    def enqueue_proposal(
        self,
        user_id: str,
        proposal: dict[str, Any],
        source_session_id: str | None = None,
        source_event_ids: list[str] | None = None,
        scope_id: str = DEFAULT_MEMORY_SCOPE_ID,
    ) -> dict[str, Any]:
        """Perform enqueue proposal."""
        normalized_user_id = self.memory_service._required_user_id(user_id)
        normalized_scope_id = self.memory_service._normalize_scope_id(scope_id)
        job = self.repository.enqueue_job(
            {
                "id": uuid4(),
                "user_id": normalized_user_id,
                "scope_id": normalized_scope_id,
                "source_session_id": self.memory_service._optional_uuid(source_session_id),
                "source_event_ids": self._uuid_list(source_event_ids or []),
                "max_attempts": max(1, int(self.settings.memory_pipeline_max_attempts or 3)),
                "proposal": proposal,
                "config": self._config_snapshot(),
            }
        )
        return self._map_job_reference(job, proposal)

    def process_next_batch(self, limit: int | None = None) -> list[dict[str, Any]]:
        """Perform process next batch."""
        batch_limit = limit or self.settings.memory_pipeline_job_batch_size
        jobs = self.repository.claim_next_jobs(max(1, int(batch_limit or 5)))
        return [self.process_claimed_job(job) for job in jobs]

    def process_claimed_job(self, job: dict[str, Any]) -> dict[str, Any]:
        """Perform process claimed job."""
        try:
            return self._process_job(job)
        except Exception as error:
            self.repository.fail_job(job["id"], str(error) or "Long-term memory pipeline failed.")
            return {"jobId": str(job["id"]), "status": "failed", "error": str(error)}

    def get_job_for_user(self, job_id: str, user_id: str) -> dict[str, Any] | None:
        """Return job for user."""
        row = self.repository.get_job_for_user(UUID(str(job_id)), str(user_id or "").strip())
        if not row:
            return None
        proposal = row.get("proposal") if isinstance(row.get("proposal"), dict) else {}
        return self._map_job_reference(row, proposal)

    def _process_job(self, job: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for process job."""
        proposal = job.get("proposal") if isinstance(job.get("proposal"), dict) else {}
        self.repository.update_job_stage(job["id"], "ingestion")
        source_text, warnings = self._build_source_text(proposal)
        source = self.repository.insert_source(
            {
                "id": uuid4(),
                "job_id": job["id"],
                "user_id": job["user_id"],
                "scope_id": job.get("scope_id") or DEFAULT_MEMORY_SCOPE_ID,
                "source_type": "chat_long_term_memory_proposal",
                "source_text": source_text,
                "raw_payload": proposal,
                "source_session_id": job.get("source_session_id"),
                "source_event_ids": job.get("source_event_ids") or [],
            }
        )

        self.repository.update_job_stage(job["id"], "processing")
        processed = self._process_proposal(proposal, source_text)
        warnings.extend(processed["warnings"])

        self.repository.update_job_stage(job["id"], "enrichment")
        enriched = self._enrich(processed["proposal"], processed["sourceText"])

        self.repository.update_job_stage(job["id"], "chunking")
        chunks = self._chunk_text(enriched["embeddingText"], enriched["metadata"])
        if not chunks:
            raise ValueError("Long-term memory pipeline produced no chunks.")

        self.repository.update_job_stage(job["id"], "embedding")
        embedded_chunks = []
        for chunk in chunks:
            embedding = self.memory_service.embedding_client.embed_text(
                chunk.text,
                "long-term memory chunk embedding",
            )
            embedded_chunks.append((chunk, embedding))

        self.repository.update_job_stage(job["id"], "indexing")
        memory = self.memory_service.save_memory(
            job["user_id"],
            {
                **enriched["proposal"],
                "embeddingText": self._truncate(enriched["embeddingText"], MAX_EMBEDDING_TEXT_LENGTH),
                "_embedding": embedded_chunks[0][1],
                "status": "pending_evaluation",
            },
            str(job["source_session_id"]) if job.get("source_session_id") else None,
            job.get("scope_id") or DEFAULT_MEMORY_SCOPE_ID,
        )
        memory_id = UUID(memory["memoryId"])
        warnings.extend(
            self._link_promoted_evidence(
                memory_id,
                job,
                enriched["proposal"],
                embedded_chunks[0][1],
            )
        )
        self.repository.insert_chunks(
            [
                {
                    "id": uuid4(),
                    "job_id": job["id"],
                    "source_id": source["id"],
                    "memory_id": memory_id,
                    "user_id": job["user_id"],
                    "scope_id": job.get("scope_id") or DEFAULT_MEMORY_SCOPE_ID,
                    "chunk_index": index,
                    "chunk_text": chunk.text,
                    "token_count": chunk.token_count,
                    "metadata": chunk.metadata,
                    "embedding_provider": "ai",
                    "embedding_model": self.settings.ai_embedding_model,
                    "embedding": embedding,
                }
                for index, (chunk, embedding) in enumerate(embedded_chunks)
            ]
        )

        self.repository.update_job_stage(job["id"], "evaluation")
        evaluation = self._evaluate_with_retries(job, memory_id, enriched, embedded_chunks, warnings)
        self.repository.insert_evaluation(
            {
                "id": uuid4(),
                "job_id": job["id"],
                "memory_id": memory_id,
                "status": evaluation["status"],
                "metrics": evaluation["metrics"],
                "warnings": evaluation["warnings"],
            }
        )
        memory_status = self._memory_status_for_evaluation(evaluation)
        self.memory_service.update_status(memory_id, memory_status)
        final_status = "completed" if memory_status == "active" else "completed_with_warnings"
        self.repository.complete_job(job["id"], memory_id, final_status)
        return {
            **memory,
            "jobId": str(job["id"]),
            "pipelineStatus": final_status,
            "memoryStatus": memory_status,
            "rejectionReason": self._rejection_reason(evaluation) if memory_status == "rejected" else None,
            "evaluation": evaluation,
        }

    def _link_promoted_evidence(
        self,
        memory_id: UUID,
        job: dict[str, Any],
        proposal: dict[str, Any],
        memory_embedding: list[float],
    ) -> list[str]:
        """Link a promoted memory to its most relevant chunks from the selected evidence sources.

        Evidence selections are user-authoritative; this method only chooses the best
        matching chunks inside those selected sources.  Linking is audit enrichment, so
        a transient lookup failure must not discard an otherwise valid promotion.
        """
        try:
            scope_id = str(job.get("scope_id") or DEFAULT_MEMORY_SCOPE_ID)
            promotion = self.evidence_repository.promotion_for_memory_job(job["id"], scope_id)
            promotion_id = promotion.get("id") if promotion else None
            source_ids = self._evidence_source_ids(proposal.get("evidenceReferences"))
            links = []
            for source_id in source_ids:
                for chunk in self.evidence_repository.top_chunks_for_memory_link(
                    scope_id,
                    source_id,
                    memory_embedding,
                ):
                    # The schema's legacy key is citation-based.  Including the chunk ID
                    # keeps separate chunks with an identical heading distinct.
                    citation = str(chunk.get("citation_label") or "Evidence").strip()
                    links.append(
                        {
                            "memory_id": memory_id,
                            "source_id": source_id,
                            "chunk_id": chunk["id"],
                            "promotion_id": promotion_id,
                            "citation_label": f"{citation} · evidence chunk {chunk['id']}",
                        }
                    )
            self.evidence_repository.insert_memory_evidence_links(links)
            return []
        except Exception:
            return ["automatic_evidence_linking_failed"]

    def _evidence_source_ids(self, references: Any) -> list[UUID]:
        """Extract unique valid evidence-source IDs from untrusted proposal JSON."""
        source_ids = []
        for reference in references if isinstance(references, list) else []:
            if not isinstance(reference, dict) or reference.get("type") != "evidence_source":
                continue
            try:
                source_id = UUID(str(reference.get("sourceId") or ""))
            except (TypeError, ValueError):
                continue
            if source_id not in source_ids:
                source_ids.append(source_id)
        return source_ids

    def _build_source_text(self, proposal: dict[str, Any]) -> tuple[str, list[str]]:
        """Internal helper for build source text."""
        source_text = str(proposal.get("sourceText") or proposal.get("embeddingText") or "").strip()
        if not source_text:
            source_text = "\n".join(
                str(part or "").strip()
                for part in [
                    proposal.get("title"),
                    proposal.get("summary"),
                    self._format_details(proposal.get("details")),
                ]
                if str(part or "").strip()
            )
        source_text = self._compact(source_text)
        warnings = []
        max_chars = max(1, int(self.settings.memory_pipeline_max_source_chars or 12000))
        if len(source_text) > max_chars:
            source_text = source_text[:max_chars].rstrip()
            warnings.append("source_truncated")
        return self._redact(source_text), warnings

    def _process_proposal(self, proposal: dict[str, Any], source_text: str) -> dict[str, Any]:
        """Internal helper for process proposal."""
        optional_metadata = normalize_optional_metadata(proposal)
        source_timestamp = optional_metadata["sourceTimestamp"]
        normalized = {
            **proposal,
            "memoryType": str(proposal.get("memoryType") or "").strip(),
            "title": self._redact(self._compact(proposal.get("title"))),
            "summary": self._redact(self._compact(proposal.get("summary"))),
            "details": proposal.get("details") if isinstance(proposal.get("details"), dict) else {},
            "systemIds": self._normalize_system_ids(proposal.get("systemIds")),
            "symptomLabels": optional_metadata["symptomLabels"],
            "causeLabels": optional_metadata["causeLabels"],
            "resolutionLabels": optional_metadata["resolutionLabels"],
            "incidentClass": optional_metadata["incidentClass"],
            "dependencyPathSystemIds": self._normalize_system_ids(
                optional_metadata["dependencyPathSystemIds"]
            ),
            "sourceTimestamp": source_timestamp.isoformat() if source_timestamp else "",
            "evidenceReferences": proposal.get("evidenceReferences")
            if isinstance(proposal.get("evidenceReferences"), list)
            else [],
            "confidence": self._bounded_confidence(proposal.get("confidence")),
            "expiresAt": proposal.get("expiresAt"),
        }
        warnings = []
        if not normalized["systemIds"]:
            raise ValueError("Long-term memory requires at least one subject system ID.")
        if not normalized["evidenceReferences"]:
            warnings.append("missing_evidence_references")
        if normalized["confidence"] < MIN_LONG_TERM_MEMORY_CONFIDENCE:
            raise ValueError("Long-term memory confidence is too low for pipeline indexing.")
        if not normalized["title"] or not normalized["summary"]:
            raise ValueError("Long-term memory pipeline requires title and summary.")
        return {"proposal": normalized, "sourceText": source_text, "warnings": warnings}

    def _enrich(self, proposal: dict[str, Any], source_text: str) -> dict[str, Any]:
        """Internal helper for enrich."""
        embedding_text = str(proposal.get("embeddingText") or "").strip()
        if not embedding_text:
            embedding_text = "\n".join(
                part
                for part in [
                    f"type: {proposal['memoryType']}",
                    f"title: {proposal['title']}",
                    f"summary: {proposal['summary']}",
                    self._format_details(proposal.get("details")),
                    *metadata_embedding_lines(proposal),
                    f"source: {source_text}",
                ]
                if part
            )
        embedding_text = self._redact(self._compact(embedding_text))
        metadata = {
            "memoryType": proposal["memoryType"],
            "systemIds": proposal.get("systemIds") or [],
            "symptomLabels": proposal.get("symptomLabels") or [],
            "causeLabels": proposal.get("causeLabels") or [],
            "resolutionLabels": proposal.get("resolutionLabels") or [],
            "incidentClass": proposal.get("incidentClass") or "",
            "dependencyPathSystemIds": proposal.get("dependencyPathSystemIds") or [],
            "sourceTimestamp": proposal.get("sourceTimestamp") or "",
            "hasEvidence": bool(proposal.get("evidenceReferences")),
            "sourceType": "chat_long_term_memory_proposal",
        }
        return {
            "proposal": proposal,
            "sourceText": source_text,
            "embeddingText": embedding_text,
            "metadata": metadata,
        }

    def _chunk_text(self, text: str, metadata: dict[str, Any]) -> list[IngestionPipelineChunk]:
        """Internal helper for chunk text."""
        tokens = self._tokens(text)
        if not tokens:
            return []
        target = max(1, int(self.settings.memory_pipeline_chunk_token_target or 220))
        overlap = max(0, min(target - 1, int(self.settings.memory_pipeline_chunk_token_overlap or 40)))
        max_chunks = max(1, int(self.settings.memory_pipeline_max_chunks or 12))
        min_tokens = max(1, int(self.settings.memory_pipeline_min_chunk_tokens or 20))
        chunks = []
        start = 0
        while start < len(tokens) and len(chunks) < max_chunks:
            end = min(len(tokens), start + target)
            chunk_tokens = tokens[start:end]
            if len(chunk_tokens) >= min_tokens or not chunks:
                chunks.append(
                    IngestionPipelineChunk(
                        text=" ".join(chunk_tokens),
                        token_count=len(chunk_tokens),
                        metadata={**metadata, "tokenStart": start, "tokenEnd": end},
                    )
                )
            if end >= len(tokens):
                break
            start = max(start + 1, end - overlap)
        return chunks

    def _evaluate_with_retries(
        self,
        job: dict[str, Any],
        memory_id: UUID,
        enriched: dict[str, Any],
        embedded_chunks: list[tuple[IngestionPipelineChunk, list[float]]],
        warnings: list[str],
    ) -> dict[str, Any]:
        """Internal helper for evaluate with retries."""
        max_attempts = max(1, int(job.get("max_attempts") or self.settings.memory_pipeline_max_attempts or 3))
        evaluation = {}
        for attempt in range(1, max_attempts + 1):
            evaluation = self._evaluate(job, memory_id, enriched, embedded_chunks, list(warnings), attempt)
            if evaluation["status"] != "failed":
                break
        return evaluation

    def _evaluate(
        self,
        job: dict[str, Any],
        memory_id: UUID,
        enriched: dict[str, Any],
        embedded_chunks: list[tuple[IngestionPipelineChunk, list[float]]],
        warnings: list[str],
        attempt: int = 1,
    ) -> dict[str, Any]:
        """Internal helper for evaluate."""
        query_embedding = embedded_chunks[0][1] if embedded_chunks else []
        top_k = max(1, int(self.settings.memory_pipeline_eval_top_k or 5))
        retrieval_results = self.repository.search_chunks(
            job.get("scope_id") or DEFAULT_MEMORY_SCOPE_ID,
            query_embedding,
            memory_type=enriched["proposal"]["memoryType"],
            system_ids=enriched["proposal"].get("systemIds") or [],
            limit=top_k,
            memory_statuses=["active", "pending_evaluation"],
        )
        retrieval_metrics = self._evaluate_self_retrieval(memory_id, retrieval_results, top_k)
        warnings.extend(self._retrieval_warnings(retrieval_metrics))

        verifier_result = self._verify_rag_evidence(enriched, embedded_chunks, retrieval_results)
        warnings.extend(self._verifier_warnings(verifier_result))

        status = self._evaluation_status(warnings, verifier_result)
        return {
            "status": status,
            "metrics": {
                "evaluationAttempt": attempt,
                "chunkCount": len(embedded_chunks),
                "embeddedChunkCount": self._embedded_chunk_count(embedded_chunks),
                **retrieval_metrics,
                "ragVerifier": verifier_result,
            },
            "warnings": list(dict.fromkeys(warnings)),
        }

    def _evaluate_self_retrieval(
        self,
        memory_id: UUID,
        retrieval_results: list[dict[str, Any]],
        top_k: int,
    ) -> dict[str, Any]:
        """Internal helper for evaluate self retrieval."""
        return {
            "selfRetrievalHit": any(str(row.get("id")) == str(memory_id) for row in retrieval_results),
            "bestSimilarity": max([float(row.get("similarity") or 0) for row in retrieval_results] or [0]),
            "topK": top_k,
        }

    def _retrieval_warnings(self, metrics: dict[str, Any]) -> list[str]:
        """Internal helper for retrieval warnings."""
        warnings = []
        if not metrics["selfRetrievalHit"]:
            warnings.append("self_retrieval_miss")
        if metrics["bestSimilarity"] < float(self.settings.memory_pipeline_eval_min_similarity or 0.65):
            warnings.append("low_self_retrieval_similarity")
        return warnings

    def _verifier_warnings(self, verifier_result: dict[str, Any]) -> list[str]:
        """Internal helper for verifier warnings."""
        status = verifier_result.get("status")
        return [f"rag_verifier_{status}"] if status in {"failed", "skipped", "unverified"} else []

    def _evaluation_status(self, warnings: list[str], verifier_result: dict[str, Any]) -> str:
        """Internal helper for evaluation status."""
        if verifier_result.get("status") in {"failed", "unverified"}:
            return "failed"
        return "warning" if warnings else "passed"

    def _memory_status_for_evaluation(self, evaluation: dict[str, Any]) -> str:
        """Internal helper for memory status for evaluation."""
        if evaluation.get("status") == "passed":
            return "active"
        if evaluation.get("status") == "warning":
            return "pending_review"
        return "rejected"

    def _rejection_reason(self, evaluation: dict[str, Any]) -> str:
        """Internal helper for rejection reason."""
        verifier = (evaluation.get("metrics") or {}).get("ragVerifier") or {}
        details = []
        details.extend(verifier.get("issues") or [])
        details.extend(verifier.get("unsupportedClaims") or [])
        details.extend(evaluation.get("warnings") or [])
        return " ".join(str(item).strip() for item in details if str(item).strip()) or (
            "Memory rejected because RAG evaluation failed."
        )

    def _embedded_chunk_count(self, embedded_chunks: list[tuple[IngestionPipelineChunk, list[float]]]) -> int:
        """Internal helper for embedded chunk count."""
        return sum(1 for _chunk, embedding in embedded_chunks if embedding)

    def _verify_rag_evidence(
        self,
        enriched: dict[str, Any],
        embedded_chunks: list[tuple[IngestionPipelineChunk, list[float]]],
        retrieval_results: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Internal helper for verify rag evidence."""
        chunks = [
            {
                "chunkIndex": index,
                "text": chunk.text,
                "tokenCount": chunk.token_count,
                "metadata": chunk.metadata,
            }
            for index, (chunk, _embedding) in enumerate(embedded_chunks)
        ]
        return self.rag_verifier.verify(
            {
                "proposal": enriched["proposal"],
                "sourceText": enriched["sourceText"],
                "chunks": chunks,
                "retrievalResults": self._summarize_retrieval_results(retrieval_results),
            }
        )

    def _summarize_retrieval_results(self, results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Internal helper for summarize retrieval results."""
        summarized = []
        for row in results[: max(1, int(self.settings.memory_pipeline_eval_top_k or 5))]:
            summarized.append(
                {
                    "memoryId": str(row.get("id") or ""),
                    "chunkId": str(row.get("chunk_id") or ""),
                    "chunkIndex": row.get("chunk_index"),
                    "chunkText": row.get("chunk_text"),
                    "similarity": row.get("similarity"),
                    "title": row.get("title"),
                    "summary": row.get("summary"),
                    "systemIds": row.get("system_ids") or [],
                }
            )
        return summarized

    def _map_job_reference(self, job: dict[str, Any], proposal: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for map job reference."""
        return {
            "type": "long_term_memory_job",
            "jobId": str(job.get("id")),
            "status": job.get("status"),
            "stage": job.get("stage"),
            "memoryId": str(job.get("memory_id")) if job.get("memory_id") else None,
            "memoryType": proposal.get("memoryType"),
            "title": proposal.get("title"),
            "summary": proposal.get("summary"),
            "systemIds": proposal.get("systemIds") or [],
            "error": job.get("error_message"),
        }

    def _config_snapshot(self) -> dict[str, Any]:
        """Internal helper for config snapshot."""
        return {
            "maxSourceChars": self.settings.memory_pipeline_max_source_chars,
            "chunkTokenTarget": self.settings.memory_pipeline_chunk_token_target,
            "chunkTokenOverlap": self.settings.memory_pipeline_chunk_token_overlap,
            "maxChunks": self.settings.memory_pipeline_max_chunks,
            "minChunkTokens": self.settings.memory_pipeline_min_chunk_tokens,
            "evalTopK": self.settings.memory_pipeline_eval_top_k,
            "evalMinSimilarity": self.settings.memory_pipeline_eval_min_similarity,
        }

    def _tokens(self, text: str) -> list[str]:
        """Internal helper for tokens."""
        return re.findall(r"\S+", str(text or ""))

    def _compact(self, value: Any) -> str:
        """Internal helper for compact."""
        return " ".join(str(value or "").split())

    def _truncate(self, value: str, max_length: int) -> str:
        """Internal helper for truncate."""
        return str(value or "")[:max(1, int(max_length))].rstrip()

    def _redact(self, text: str) -> str:
        """Internal helper for redact."""
        redacted = str(text or "")
        for pattern in self._secret_patterns:
            redacted = pattern.sub(lambda match: f"{match.group(1) if match.groups() else 'secret'}=<redacted>", redacted)
        return redacted

    def _normalize_system_ids(self, value: Any) -> list[str]:
        """Internal helper for normalize system ids."""
        if not isinstance(value, list):
            return []
        return list(dict.fromkeys(str(item or "").strip() for item in value if str(item or "").strip()))[:20]

    def _bounded_confidence(self, value: Any) -> float:
        """Internal helper for bounded confidence."""
        try:
            return max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            return 0.0

    def _uuid_list(self, values: list[str]) -> list[UUID]:
        """Internal helper for uuid list."""
        uuids = []
        for value in values:
            try:
                uuids.append(UUID(str(value)))
            except ValueError:
                continue
        return uuids

    def _format_details(self, details: Any) -> str:
        """Internal helper for format details."""
        if not isinstance(details, dict):
            return ""
        parts = []
        for key in ("likelyCause", "impact", "resolution", "dependencyPath", "observedSignals"):
            value = details.get(key)
            if value:
                parts.append(f"{key}: {value}")
        return "\n".join(parts)


def run_worker_once(limit: int | None = None) -> list[dict[str, Any]]:
    """Perform run worker once."""
    return IngestionPipelineService().process_next_batch(limit)


def run_worker_loop(limit: int | None = None, sleep_seconds: float = 5.0) -> None:
    """Perform run worker loop."""
    service = IngestionPipelineService()
    while True:
        results = service.process_next_batch(limit)
        if results:
            print("[MemoryPipeline]", {"processed": len(results), "results": results})
        time.sleep(max(0.1, float(sleep_seconds)))


def main(argv: list[str] | None = None) -> None:
    """Perform main."""
    parser = argparse.ArgumentParser(description="Process queued long-term memory pipeline jobs.")
    parser.add_argument("--once", action="store_true", help="Process one batch and exit.")
    parser.add_argument("--loop", action="store_true", help="Continuously process queued jobs.")
    parser.add_argument("--limit", type=int, default=None, help="Maximum jobs to claim per batch.")
    parser.add_argument("--sleep-seconds", type=float, default=5.0, help="Delay between loop iterations.")
    args = parser.parse_args(argv)
    if args.loop:
        run_worker_loop(args.limit, args.sleep_seconds)
        return
    results = run_worker_once(args.limit)
    print("[MemoryPipeline]", {"processed": len(results), "results": results})

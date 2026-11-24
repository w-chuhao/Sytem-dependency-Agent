"""Tests for ingestion pipeline behavior."""

from datetime import UTC, datetime
from uuid import UUID

from backend.app.services.memory.ingestion import IngestionPipelineService


class FakeSettings:
    """Test double for fake settings scenarios."""
    ai_embedding_model = "text-embedding-004"
    memory_pipeline_job_batch_size = 5
    memory_pipeline_max_attempts = 3
    memory_pipeline_max_source_chars = 12000
    memory_pipeline_chunk_token_target = 6
    memory_pipeline_chunk_token_overlap = 2
    memory_pipeline_max_chunks = 3
    memory_pipeline_min_chunk_tokens = 1
    memory_pipeline_eval_top_k = 5
    memory_pipeline_eval_min_similarity = 0.65


class FakeEmbeddingClient:
    """Test double for fake embedding client scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.requests = []

    def embed_text(self, text, purpose="embedding"):
        """Perform embed text."""
        self.requests.append((purpose, text))
        return [0.1, 0.2, 0.3]


class FakeMemoryService:
    """Test double for fake memory service scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.embedding_client = FakeEmbeddingClient()
        self.saved = []
        self.status_updates = []

    def _required_user_id(self, user_id):
        """Internal helper for required user id."""
        normalized = str(user_id or "").strip()
        if not normalized:
            raise ValueError("userId is required.")
        return normalized

    def _optional_uuid(self, value):
        """Internal helper for optional uuid."""
        return UUID(str(value)) if value else None

    def _normalize_scope_id(self, scope_id):
        """Internal helper for normalize scope id."""
        return str(scope_id or "").strip() or "default-team"

    def save_memory(self, user_id, proposal, source_session_id=None, scope_id="default-team"):
        """Perform save memory."""
        self.saved.append((user_id, proposal, source_session_id, scope_id))
        return {
            "type": "long_term_memory",
            "memoryId": "11111111-1111-1111-1111-111111111111",
            "memoryType": proposal["memoryType"],
            "title": proposal["title"],
            "summary": proposal["summary"],
            "systemIds": proposal.get("systemIds", []),
            "confidence": proposal.get("confidence", 0),
            "evidenceReferences": proposal.get("evidenceReferences", []),
            "createdAt": "2026-06-29T00:00:00+00:00",
            "updatedAt": "2026-06-29T00:00:00+00:00",
        }

    def update_status(self, memory_id, status):
        """Update status."""
        self.status_updates.append((str(memory_id), status))
        return None


class FakeRagVerifier:
    """Test double for fake rag verifier scenarios."""
    def __init__(self, result=None):
        """Internal helper for initialize the instance."""
        self.result = result or {
            "status": "skipped",
            "model": "fake-verifier",
            "issues": [],
            "unsupportedClaims": [],
            "groundedness": None,
            "coverage": None,
            "citationUsefulness": None,
        }
        self.inputs = []

    def verify(self, input_data):
        """Perform verify."""
        self.inputs.append(input_data)
        return self.result


class FakePipelineRepository:
    """Test double for fake pipeline repository scenarios."""
    def __init__(self):
        """Internal helper for initialize the instance."""
        self.jobs = []
        self.stages = []
        self.sources = []
        self.chunks = []
        self.evaluations = []
        self.completed = []
        self.failed = []

    def enqueue_job(self, job):
        """Perform enqueue job."""
        row = {
            **job,
            "status": "queued",
            "stage": "ingestion",
            "memory_id": None,
            "created_at": datetime(2026, 6, 29, tzinfo=UTC),
            "updated_at": datetime(2026, 6, 29, tzinfo=UTC),
        }
        self.jobs.append(row)
        return row

    def claim_next_jobs(self, limit):
        """Perform claim next jobs."""
        return self.jobs[:limit]

    def update_job_stage(self, job_id, stage):
        """Update job stage."""
        self.stages.append((job_id, stage))

    def insert_source(self, source):
        """Perform insert source."""
        self.sources.append(source)
        return source

    def insert_chunks(self, chunks):
        """Perform insert chunks."""
        self.chunks.extend(chunks)
        return chunks

    def insert_evaluation(self, evaluation):
        """Perform insert evaluation."""
        self.evaluations.append(evaluation)
        return evaluation

    def search_chunks(
        self,
        scope_id,
        query_embedding,
        memory_type="",
        system_ids=None,
        limit=5,
        memory_statuses=None,
    ):
        """Perform search chunks."""
        self.search_request = (scope_id, query_embedding, memory_type, system_ids, limit, memory_statuses)
        return [
            {
                "id": UUID("11111111-1111-1111-1111-111111111111"),
                "similarity": 0.9,
            }
        ]

    def complete_job(self, job_id, memory_id, status):
        """Perform complete job."""
        self.completed.append((job_id, memory_id, status))

    def fail_job(self, job_id, message):
        """Perform fail job."""
        self.failed.append((job_id, message))


class FakeEvidenceRepository:
    """Keep pipeline evaluation offline, including automatic evidence linking."""

    def promotion_for_memory_job(self, job_id, scope_id):
        return None

    def insert_memory_evidence_links(self, links):
        assert links == []


def build_service(rag_verifier=None):
    """Build service."""
    service = IngestionPipelineService(
        FakePipelineRepository(),
        FakeMemoryService(),
        rag_verifier or FakeRagVerifier(),
        evidence_repository=FakeEvidenceRepository(),
    )
    service.settings = FakeSettings()
    return service


def test_pipeline_enqueues_validated_proposal_as_job_reference():
    """Verify pipeline enqueues validated proposal as job reference."""
    service = build_service()

    jobs = service.enqueue_many(
        " local-user ",
        [
            {
                "memoryType": "resolution_note",
                "title": "Checkout timeout",
                "summary": "Checkout failed after payment-api timeouts.",
                "confidence": 0.9,
                "systemIds": ["checkout-api"],
                "details": {"admission": {"version": "reviewed-learning-v1", "candidateKind": "undocumented_outcome",
                    "userStatement": "Recovered after rollback", "reportedOutcome": "Recovered", "action": "rollback",
                    "noveltyRationale": "Not yet documented", "conditions": "Attributed user report", "cases": []}},
            }
        ],
        source_session_id="22222222-2222-2222-2222-222222222222",
    )

    assert jobs[0]["type"] == "long_term_memory_job"
    assert jobs[0]["status"] == "queued"
    assert service.repository.jobs[0]["user_id"] == "local-user"
    assert service.repository.jobs[0]["scope_id"] == "default-team"
    assert service.repository.jobs[0]["config"]["chunkTokenTarget"] == 6


def test_pipeline_processes_job_through_chunks_embeddings_and_evaluation():
    """Verify pipeline processes job through chunks embeddings and evaluation."""
    service = build_service()
    proposal = {
        "memoryType": "failure_pattern",
        "title": "Checkout timeout",
        "summary": "Checkout failed after payment-api timeout spikes.",
        "confidence": 0.9,
        "systemIds": ["checkout-api", "payment-api"],
        "details": {"likelyCause": "payment-api degradation"},
        "evidenceReferences": [{"type": "tool_trace"}],
        "sourceText": "Checkout failed repeatedly after payment-api timeout spikes and recovered after worker restart.",
    }
    job = service.repository.enqueue_job(
        {
            "id": UUID("33333333-3333-3333-3333-333333333333"),
            "user_id": "local-user",
            "scope_id": "default-team",
            "source_session_id": UUID("22222222-2222-2222-2222-222222222222"),
            "source_event_ids": [],
            "max_attempts": 3,
            "proposal": proposal,
            "config": {},
        }
    )

    result = service.process_claimed_job(job)

    assert result["pipelineStatus"] == "completed_with_warnings"
    assert [stage for _job_id, stage in service.repository.stages] == [
        "ingestion",
        "processing",
        "enrichment",
        "chunking",
        "embedding",
        "indexing",
        "evaluation",
    ]
    assert len(service.repository.chunks) > 1
    assert service.repository.sources[0]["scope_id"] == "default-team"
    assert service.repository.chunks[0]["scope_id"] == "default-team"
    assert service.memory_service.embedding_client.requests[0][0] == "long-term memory chunk embedding"
    assert service.memory_service.saved[0][1]["_embedding"] == [0.1, 0.2, 0.3]
    assert service.memory_service.saved[0][1]["status"] == "pending_evaluation"
    assert service.memory_service.saved[0][3] == "default-team"
    assert service.memory_service.status_updates == [
        ("11111111-1111-1111-1111-111111111111", "pending_review")
    ]
    assert result["memoryStatus"] == "pending_review"
    assert service.repository.evaluations[0]["status"] == "warning"
    assert "rag_verifier_skipped" in service.repository.evaluations[0]["warnings"]
    assert service.repository.evaluations[0]["metrics"]["ragVerifier"]["status"] == "skipped"


def test_pipeline_evaluation_warns_when_self_retrieval_misses():
    """Verify pipeline evaluation warns when self retrieval misses."""
    service = build_service()
    service.repository.search_chunks = lambda *_args, **_kwargs: []
    proposal = {
        "memoryType": "investigation_summary",
        "title": "AUTH-SVC check",
        "summary": "AUTH-SVC affected downstream payment services.",
        "confidence": 0.9,
        "systemIds": ["AUTH-SVC"],
        "evidenceReferences": [{"type": "tool_trace"}],
    }
    job = service.repository.enqueue_job(
        {
            "id": UUID("33333333-3333-3333-3333-333333333333"),
            "user_id": "local-user",
            "scope_id": "default-team",
            "source_session_id": None,
            "source_event_ids": [],
            "max_attempts": 3,
            "proposal": proposal,
            "config": {},
        }
    )

    result = service.process_claimed_job(job)

    assert result["pipelineStatus"] == "completed_with_warnings"
    assert result["memoryStatus"] == "pending_review"
    assert "self_retrieval_miss" in service.repository.evaluations[0]["warnings"]


def test_pipeline_rejects_proposal_without_subject_systems():
    """Verify pipeline rejects proposal without subject systems."""
    service = build_service()
    proposal = {
        "memoryType": "resolution_note",
        "title": "Checkout recovery",
        "summary": "Checkout recovered after payment-api stabilized.",
        "confidence": 0.9,
        "evidenceReferences": [{"type": "tool_trace"}],
    }
    job = service.repository.enqueue_job(
        {
            "id": UUID("33333333-3333-3333-3333-333333333333"),
            "user_id": "local-user",
            "scope_id": "default-team",
            "source_session_id": None,
            "source_event_ids": [],
            "max_attempts": 3,
            "proposal": proposal,
            "config": {},
        }
    )

    result = service.process_claimed_job(job)

    assert result["status"] == "failed"
    assert "subject system ID" in result["error"]
    assert service.memory_service.saved == []


def test_pipeline_evaluation_runs_rag_verifier_with_indexed_chunks():
    """Verify pipeline evaluation runs rag verifier with indexed chunks."""
    verifier = FakeRagVerifier(
        {
            "status": "passed",
            "model": "fake-verifier",
            "issues": [],
            "unsupportedClaims": [],
            "groundedness": 1,
            "coverage": 1,
            "citationUsefulness": 0.8,
        }
    )
    service = build_service(verifier)
    proposal = {
        "memoryType": "failure_pattern",
        "title": "Checkout timeout",
        "summary": "Checkout failed after payment-api timeout spikes.",
        "confidence": 0.9,
        "systemIds": ["checkout-api", "payment-api"],
        "details": {"likelyCause": "payment-api degradation"},
        "evidenceReferences": [{"type": "tool_trace"}],
        "sourceText": "Checkout failed repeatedly after payment-api timeout spikes.",
    }
    job = service.repository.enqueue_job(
        {
            "id": UUID("33333333-3333-3333-3333-333333333333"),
            "user_id": "local-user",
            "scope_id": "default-team",
            "source_session_id": None,
            "source_event_ids": [],
            "max_attempts": 3,
            "proposal": proposal,
            "config": {},
        }
    )

    result = service.process_claimed_job(job)

    assert result["pipelineStatus"] == "completed_with_warnings"
    assert result["memoryStatus"] == "pending_review"
    assert verifier.inputs[0]["proposal"]["summary"] == proposal["summary"]
    assert verifier.inputs[0]["sourceText"] == proposal["sourceText"]
    assert verifier.inputs[0]["chunks"][0]["text"]
    assert service.repository.evaluations[0]["metrics"]["ragVerifier"]["groundedness"] == 1


def test_pipeline_evaluation_warns_when_rag_verifier_fails():
    """Verify pipeline evaluation warns when rag verifier fails."""
    verifier = FakeRagVerifier(
        {
            "status": "failed",
            "model": "fake-verifier",
            "issues": ["Summary claims a resolution not present in the source."],
            "unsupportedClaims": ["Recovered after cache flush."],
            "groundedness": 0.2,
            "coverage": 0.4,
            "citationUsefulness": 0.3,
        }
    )
    service = build_service(verifier)
    proposal = {
        "memoryType": "failure_pattern",
        "title": "Checkout timeout",
        "summary": "Checkout recovered after cache flush.",
        "confidence": 0.9,
        "systemIds": ["checkout-api"],
        "evidenceReferences": [{"type": "tool_trace"}],
        "sourceText": "Checkout failed repeatedly after payment-api timeout spikes.",
    }
    job = service.repository.enqueue_job(
        {
            "id": UUID("33333333-3333-3333-3333-333333333333"),
            "user_id": "local-user",
            "scope_id": "default-team",
            "source_session_id": None,
            "source_event_ids": [],
            "max_attempts": 3,
            "proposal": proposal,
            "config": {},
        }
    )

    result = service.process_claimed_job(job)

    assert result["pipelineStatus"] == "completed_with_warnings"
    assert result["memoryStatus"] == "rejected"
    assert result["rejectionReason"]
    assert len(verifier.inputs) == 3
    assert service.repository.evaluations[0]["status"] == "failed"
    assert "rag_verifier_failed" in service.repository.evaluations[0]["warnings"]
    assert service.repository.evaluations[0]["metrics"]["ragVerifier"]["unsupportedClaims"] == [
        "Recovered after cache flush."
    ]

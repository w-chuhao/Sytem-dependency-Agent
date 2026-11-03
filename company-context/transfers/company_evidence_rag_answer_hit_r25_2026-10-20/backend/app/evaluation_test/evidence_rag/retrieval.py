"""Use the company document search without constructing text or ingestion clients."""

from typing import Any


class DocumentRetrievalAdapter:
    """Expose actual backend diagnostics for the same filtered retrieval call."""

    def __init__(self, retrieval: Any, settings: Any):
        self.retrieval = retrieval
        self.settings = settings

    def search_with_backend(self, **arguments) -> tuple[list[dict[str, Any]], str]:
        results = self.retrieval.search(**arguments)
        return results, self.retrieval.last_search_backend


def create_document_retrieval_service() -> DocumentRetrievalAdapter:
    """Reuse live provider-neutral settings, repositories, embeddings, and ranking."""
    from ...core.config import get_settings
    from ...repositories.evidence_repository import EvidenceRepository
    from ...services.ai_model import AIEmbeddingClient
    from ...services.evidence.retrieval import EvidenceRetrievalService

    settings = get_settings()
    retrieval = EvidenceRetrievalService(
        EvidenceRepository(), AIEmbeddingClient(),
        default_limit=settings.evidence_retrieval_default_limit,
        embedding_dimensions=settings.ai_embedding_dimensions,
    )
    return DocumentRetrievalAdapter(retrieval, settings)

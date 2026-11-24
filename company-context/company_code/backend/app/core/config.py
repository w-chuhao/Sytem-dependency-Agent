"""Runtime configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings sourced from environment variables and backend/.env."""

    neo4j_uri: str = ""
    neo4j_user: str = ""
    neo4j_password: str = ""
    postgres_dsn: str = ""
    port: int = 8000
    ai_model_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("AI_MODEL_API_KEY"),
    )
    ai_model_name: str = Field(
        default="",
        validation_alias=AliasChoices("AI_MODEL_NAME"),
    )
    ai_verifier_model: str = Field(
        default="",
        validation_alias=AliasChoices("AI_VERIFIER_MODEL"),
    )
    ai_agent: str = Field(default="", validation_alias=AliasChoices("AI_AGENT"))
    ai_agent_api_key: str = Field(default="", validation_alias=AliasChoices("AI_AGENT_API_KEY"))
    ai_agent_base_url: str = Field(default="", validation_alias=AliasChoices("AI_AGENT_BASE_URL"))
    ai_embedding_model: str = Field(
        default="Qwen/Qwen3-Embedding-4B",
        validation_alias=AliasChoices("AI_EMBEDDING_MODEL"),
    )
    ai_model_base_url: str = Field(default="", validation_alias=AliasChoices("AI_MODEL_BASE_URL"))
    ai_request_timeout_seconds: float = Field(default=90.0, validation_alias=AliasChoices("AI_REQUEST_TIMEOUT_SECONDS"))
    ai_model_max_output_tokens: int = Field(default=4096, validation_alias=AliasChoices("AI_MODEL_MAX_OUTPUT_TOKENS"))
    ai_verifier_max_output_tokens: int = Field(default=4096, validation_alias=AliasChoices("AI_VERIFIER_MAX_OUTPUT_TOKENS"))
    ai_embedding_dimensions: int = Field(default=2560, validation_alias=AliasChoices("AI_EMBEDDING_DIMENSIONS"))
    vector_hnsw_ef_search: int = Field(default=40, validation_alias=AliasChoices("VECTOR_HNSW_EF_SEARCH"))
    memory_pipeline_job_batch_size: int = Field(default=5, validation_alias=AliasChoices("MEMORY_PIPELINE_JOB_BATCH_SIZE"))
    memory_pipeline_max_attempts: int = Field(default=3, validation_alias=AliasChoices("MEMORY_PIPELINE_MAX_ATTEMPTS"))
    memory_pipeline_max_source_chars: int = Field(default=12000, validation_alias=AliasChoices("MEMORY_PIPELINE_MAX_SOURCE_CHARS"))
    memory_pipeline_chunk_token_target: int = Field(default=220, validation_alias=AliasChoices("MEMORY_PIPELINE_CHUNK_TOKEN_TARGET"))
    memory_pipeline_chunk_token_overlap: int = Field(default=40, validation_alias=AliasChoices("MEMORY_PIPELINE_CHUNK_TOKEN_OVERLAP"))
    memory_pipeline_max_chunks: int = Field(default=12, validation_alias=AliasChoices("MEMORY_PIPELINE_MAX_CHUNKS"))
    memory_pipeline_min_chunk_tokens: int = Field(default=20, validation_alias=AliasChoices("MEMORY_PIPELINE_MIN_CHUNK_TOKENS"))
    memory_pipeline_eval_top_k: int = Field(default=5, validation_alias=AliasChoices("MEMORY_PIPELINE_EVAL_TOP_K"))
    memory_pipeline_eval_min_similarity: float = Field(default=0.65, validation_alias=AliasChoices("MEMORY_PIPELINE_EVAL_MIN_SIMILARITY"))
    long_term_memory_recall_min_similarity: float = Field(default=0.75, validation_alias=AliasChoices("LONG_TERM_MEMORY_RECALL_MIN_SIMILARITY"))
    long_term_memory_recall_min_overlap_terms: int = Field(default=2, validation_alias=AliasChoices("LONG_TERM_MEMORY_RECALL_MIN_OVERLAP_TERMS"))
    # Live recall is filtered deterministically; final-answer verification evaluates any recalled memory with graph evidence.
    long_term_memory_recall_verifier_enabled: bool = Field(default=False, validation_alias=AliasChoices("LONG_TERM_MEMORY_RECALL_VERIFIER_ENABLED"))
    long_term_memory_recall_verifier_fail_closed: bool = Field(default=False, validation_alias=AliasChoices("LONG_TERM_MEMORY_RECALL_VERIFIER_FAIL_CLOSED"))
    long_term_memory_recall_debug_logging: bool = Field(default=True, validation_alias=AliasChoices("LONG_TERM_MEMORY_RECALL_DEBUG_LOGGING"))
    max_concurrent_graph_chat_requests: int = Field(default=5, validation_alias=AliasChoices("MAX_CONCURRENT_GRAPH_CHAT_REQUESTS"))
    # Complete rendered prompt caps in UTF-8 bytes, not provider context-window sizes.
    ai_context_agent_max_bytes: int = Field(default=65536, gt=0)
    ai_context_writer_max_bytes: int = Field(default=98304, gt=0)
    ai_context_verifier_max_bytes: int = Field(default=131072, gt=0)
    ai_context_fallback_max_bytes: int = Field(default=65536, gt=0)
    graph_chat_concurrency_timeout_seconds: float = Field(default=60.0, validation_alias=AliasChoices("GRAPH_CHAT_CONCURRENCY_TIMEOUT_SECONDS"))
    session_lock_timeout_seconds: float = Field(default=90.0, validation_alias=AliasChoices("SESSION_LOCK_TIMEOUT_SECONDS"))
    max_concurrent_memory_jobs: int = Field(default=2, validation_alias=AliasChoices("MAX_CONCURRENT_MEMORY_JOBS"))
    telegram_bot_token: str = ""
    system_candidate_pool_limit: int = 20
    evidence_upload_dir: str = Field(default="/app/data/evidence_uploads", validation_alias=AliasChoices("EVIDENCE_UPLOAD_DIR"))
    evidence_max_upload_bytes: int = Field(default=10_000_000, validation_alias=AliasChoices("EVIDENCE_MAX_UPLOAD_BYTES"))
    evidence_chunk_token_target: int = Field(default=150, validation_alias=AliasChoices("EVIDENCE_CHUNK_TOKEN_TARGET"))
    evidence_chunk_token_overlap: int = Field(default=20, validation_alias=AliasChoices("EVIDENCE_CHUNK_TOKEN_OVERLAP"))
    evidence_retrieval_default_limit: int = Field(default=5, validation_alias=AliasChoices("EVIDENCE_RETRIEVAL_DEFAULT_LIMIT"))
    evidence_search_backend: Literal["auto", "postgres", "opensearch"] = Field(default="auto", validation_alias="EVIDENCE_SEARCH_BACKEND")
    evidence_ranking_method: Literal["legacy", "rrf"] = Field(default="legacy", validation_alias="EVIDENCE_RANKING_METHOD")
    evidence_exact_match_boost_enabled: bool = Field(default=False, validation_alias="EVIDENCE_EXACT_MATCH_BOOST_ENABLED")
    evidence_reranker_enabled: bool = Field(default=False, validation_alias="EVIDENCE_RERANKER_ENABLED")
    evidence_reranker_url: str = Field(default="", validation_alias="EVIDENCE_RERANKER_URL")
    evidence_reranker_api_key: str = Field(default="", validation_alias="EVIDENCE_RERANKER_API_KEY")
    evidence_reranker_model: str = Field(default="", validation_alias="EVIDENCE_RERANKER_MODEL")
    evidence_reranker_candidate_limit: int = Field(default=40, ge=20, le=40, validation_alias="EVIDENCE_RERANKER_CANDIDATE_LIMIT")
    evidence_reranker_max_chars: int = Field(default=4000, ge=100, le=8000, validation_alias="EVIDENCE_RERANKER_MAX_CHARS")
    evidence_reranker_timeout_seconds: float = Field(default=3.0, ge=0.1, le=10, validation_alias="EVIDENCE_RERANKER_TIMEOUT_SECONDS")
    opensearch_url: str = Field(default="", validation_alias="OPENSEARCH_URL")
    opensearch_username: str = Field(default="", validation_alias="OPENSEARCH_USERNAME")
    opensearch_password: str = Field(default="", validation_alias="OPENSEARCH_PASSWORD")
    opensearch_ca_cert: str = Field(default="", validation_alias="OPENSEARCH_CA_CERT")
    opensearch_evidence_index: str = Field(default="evidence-chunks-v1", validation_alias="OPENSEARCH_EVIDENCE_INDEX")
    opensearch_memory_index: str = Field(default="memory-chunks-v1", validation_alias="OPENSEARCH_MEMORY_INDEX")
    opensearch_timeout_seconds: float = Field(default=5.0, ge=0.1, le=60, validation_alias="OPENSEARCH_TIMEOUT_SECONDS")
    evidence_conversion_engine: Literal["docling", "native"] = Field(default="docling", validation_alias="EVIDENCE_CONVERSION_ENGINE")
    docling_url: str = Field(default="http://localhost:5001", validation_alias="DOCLING_URL")
    docling_api_key: str = Field(default="", validation_alias="DOCLING_API_KEY")
    docling_version: str = Field(default="1.36.0", validation_alias="DOCLING_VERSION")
    docling_http_runtime: str = Field(default="docling-serve", validation_alias="DOCLING_HTTP_RUNTIME")
    docling_timeout_seconds: float = Field(default=600, ge=1, le=1800, validation_alias="DOCLING_TIMEOUT_SECONDS")
    docling_backend: Literal["python", "http"] = Field(default="python", validation_alias="DOCLING_BACKEND")
    docling_python_version: str = Field(default="2.92.0", validation_alias="DOCLING_PYTHON_VERSION")
    docling_python_executable: str = Field(default="/opt/docling/bin/python", validation_alias="DOCLING_PYTHON_EXECUTABLE")
    docling_artifacts_path: str = Field(default="/opt/docling-models", validation_alias="DOCLING_ARTIFACTS_PATH")
    docling_ocr_languages: list[str] = Field(default_factory=lambda: ["en"], validation_alias="DOCLING_OCR_LANGUAGES")
    docling_num_threads: int = Field(default=2, ge=1, le=16, validation_alias="DOCLING_NUM_THREADS")
    docling_max_pages: int = Field(default=200, ge=1, le=1000, validation_alias="DOCLING_MAX_PAGES")

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings instance."""

    return Settings()

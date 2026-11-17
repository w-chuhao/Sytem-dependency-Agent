"""Non-secret configuration provenance for repeatable retrieval comparisons."""

import hashlib


SETTING_FIELDS = (
    "ai_embedding_model", "ai_embedding_dimensions", "evidence_search_backend",
    "evidence_ranking_method", "evidence_exact_match_boost_enabled",
    "evidence_reranker_enabled", "evidence_reranker_model",
    "evidence_reranker_candidate_limit", "evidence_reranker_max_chars",
    "evidence_reranker_timeout_seconds",
)


def run_settings(service, case_path, *, limit, anchors, window):
    settings = getattr(service, "settings", None)
    return {"caseFileSha256": hashlib.sha256(case_path.read_bytes()).hexdigest(),
            "settings": {key: getattr(settings, key, None) for key in SETTING_FIELDS},
            "retrievalLimit": limit, "contextAnchors": anchors, "contextWindow": window,
            "contextScoring": "cited_child_passages_only",
            "corpusFreshness": "not_verified"}

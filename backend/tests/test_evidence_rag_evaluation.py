"""Validation and opt-in live execution for user-authored evidence-RAG cases."""

import json
import os
from pathlib import Path

import pytest

try:  # Container image: /app is the Python package root.
    from app.evaluation_test.evidence_rag import evaluate_case, load_cases
    from app.services.evidence import EvidenceService
except ModuleNotFoundError:  # Repository-root pytest: backend is the package root.
    from backend.app.evaluation_test.evidence_rag import evaluate_case, load_cases
    from backend.app.services.evidence import EvidenceService


EVALUATION_DIR = Path(__file__).resolve().parents[1] / "app" / "evaluation_test" / "evidence_rag"
TEMPLATE_PATH = EVALUATION_DIR / "evaluation_cases.template.json"
DEFAULT_CASES_PATH = EVALUATION_DIR / "evaluation_cases.json"


def test_evidence_rag_template_has_a_valid_case_contract():
    """Keep the committed fill-in template parseable and structurally useful."""
    payload = load_cases(TEMPLATE_PATH)

    assert len(payload["cases"]) >= 6
    assert {case["expectedOutcome"] for case in payload["cases"]} >= {
        "answer",
        "answer_with_graph_context",
        "insufficient_evidence",
    }


def test_evidence_rag_answer_case_can_omit_chunk_and_citation_assertions():
    class RetrievalService:
        def search(self, **_kwargs):
            return [{
                "sourceId": "source-1",
                "chunkId": "chunk-1",
                "text": "Increase retry timeout to 30 seconds.",
            }]

    case = {
        "caseId": "source-and-span-only",
        "question": "What mitigation is recommended?",
        "expectedOutcome": "answer",
        "systemIds": [],
        "filters": {},
        "conversationHistory": [],
        "expectedSourceIds": ["source-1"],
        "expectedChunkIds": [],
        "expectedAnswerSpans": ["Increase retry timeout to 30 seconds."],
        "expectedCitations": [],
    }

    assert evaluate_case(RetrievalService(), case, scope_id="team-a")["passed"] is True


def test_filled_evidence_rag_cases_against_live_retrieval():
    """Run only when explicitly enabled because it calls Postgres and embeddings."""
    if os.getenv("RUN_EVIDENCE_RAG_EVALUATION") != "1":
        pytest.skip("Set RUN_EVIDENCE_RAG_EVALUATION=1 to run filled evidence-RAG cases live.")

    case_path = Path(os.getenv("EVIDENCE_RAG_EVALUATION_CASES") or DEFAULT_CASES_PATH)
    payload = load_cases(case_path, require_filled=True)
    scope_id = str(os.getenv("EVIDENCE_RAG_EVALUATION_SCOPE") or payload.get("scopeId") or "").strip()
    if not scope_id:
        pytest.fail("Set EVIDENCE_RAG_EVALUATION_SCOPE or scopeId in the case file.")

    service = EvidenceService()
    results = [
        evaluate_case(service, case, scope_id=scope_id)
        for case in payload["cases"]
    ]
    failures = [result for result in results if not result["passed"]]
    assert not failures, "Evidence RAG evaluation failures:\n" + json.dumps(failures, indent=2)

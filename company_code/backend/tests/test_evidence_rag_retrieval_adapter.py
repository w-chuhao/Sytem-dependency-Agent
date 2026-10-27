"""Company evaluator integration without database or model-provider calls."""

from types import SimpleNamespace

import pytest

try:
    from app.evaluation_test.evidence_rag import validate_cases
    from app.evaluation_test.evidence_rag.retrieval import DocumentRetrievalAdapter
except ModuleNotFoundError:
    from backend.app.evaluation_test.evidence_rag import validate_cases
    from backend.app.evaluation_test.evidence_rag.retrieval import DocumentRetrievalAdapter


@pytest.mark.parametrize("backend", ["opensearch", "postgres"])
def test_adapter_preserves_filters_and_empty_result_backend(backend):
    class Retrieval:
        def search(self, **arguments):
            self.last_search_backend = backend
            assert arguments == {
                "query": "timeout", "scope_id": "team", "system_ids": ["payments"],
                "filters": {"documentType": "runbook"}, "limit": 10,
            }
            return []

    settings = SimpleNamespace(evidence_search_backend="opensearch")
    service = DocumentRetrievalAdapter(Retrieval(), settings)
    assert service.search_with_backend(
        query="timeout", scope_id="team", system_ids=["payments"],
        filters={"documentType": "runbook"}, limit=10,
    ) == ([], backend)
    assert service.settings is settings


@pytest.mark.parametrize("field,value", [
    ("systemIds", [None]), ("expectedSourceIds", [""]), ("expectedChunkIds", [42]),
    ("standaloneRetrievalQuery", 42),
])
def test_company_input_validation_is_preserved(field, value):
    case = {
        "caseId": "validation", "question": "What happened?", "expectedOutcome": "answer",
        "systemIds": [], "filters": {}, "conversationHistory": [],
        "expectedSourceIds": [], "expectedChunkIds": [], "expectedCitations": [],
        "expectedAnswerSpans": ["restart workers"], field: value,
    }
    with pytest.raises(ValueError):
        validate_cases({"cases": [case]})

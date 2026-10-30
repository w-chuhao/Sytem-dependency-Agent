"""Document review gates derived indexing and preserves source quotations."""

from copy import deepcopy
from types import SimpleNamespace

import pytest

from backend.app.services.evidence.document_review import (
    DocumentReviewService, digest, passages, typed_chunks, validate_review,
)


def example(subtype="incident_report"):
    records = [{"text": "Database timeout. Restarting the database restored service.",
                "token_count": 8, "metadata": {"sectionId": "section-1", "headings": ["Resolution"], "pageNumbers": [2]}}]
    key = next(iter(passages(records)))
    review = {"documentSubtype": subtype, "sourceChecksum": "abc", "passageDigest": digest(passages(records)),
              "sectionId": "", "status": "reviewed", "items": [{"field": "resolution", "text": "Restart database",
              "quote": "Restarting the database restored service.", "passageId": key, "decision": "accepted"}]}
    return records, review


def test_approved_field_embeds_representation_but_returns_exact_quote():
    records, review = example()
    review = validate_review(review, records, "abc")
    result = typed_chunks(records, {"checksum": "abc", "metadata": {"documentReviews": {"document": review}}})
    assert result[0] == records[0]
    assert result[1]["text"] == review["items"][0]["quote"]
    assert result[1]["metadata"]["embeddingText"] == "Restart database"
    assert result[1]["metadata"]["pageNumbers"] == [2]


@pytest.mark.parametrize("change", ["checksum", "passages", "quote", "decision", "field"])
def test_invalid_or_stale_review_is_rejected(change):
    records, review = example()
    if change == "checksum": review["sourceChecksum"] = "changed"
    if change == "passages": records[0]["text"] += " New content."
    if change == "quote": review["items"][0]["quote"] = "Imaginary evidence"
    if change == "decision": review["items"][0]["decision"] = "autoapproved"
    if change == "field": review["items"][0]["field"] = "arbitrary"
    with pytest.raises(ValueError): validate_review(review, records, "abc")


@pytest.mark.parametrize("status,decision", [("proposed", "accepted"), ("reviewed", "rejected"), ("reviewed", "pending")])
def test_unapproved_items_do_not_enter_index(status, decision):
    records, review = example()
    review.update(status=status)
    review["items"][0]["decision"] = decision
    assert typed_chunks(records, {"checksum": "abc", "metadata": {"documentReviews": {"document": review}}}) == records


def test_refresh_maps_quote_to_same_location_and_blocks_missing_quote():
    records, review = example()
    review = validate_review(review, records, "abc")
    records[0]["text"] += " Additional detail."
    source = {"checksum": "abc", "metadata": {"documentReviews": {"document": review}}}
    assert len(typed_chunks(records, source)) == 2
    records[0]["metadata"]["pageNumbers"] = [3]
    with pytest.raises(ValueError): typed_chunks(records, source)


def test_faq_question_embedding_returns_paired_answer():
    records = [{"text": "Q: How do I recover?\nA: Restart the database.", "metadata": {}, "token_count": 10}]
    review = {"status": "reviewed", "sourceChecksum": "abc", "documentSubtype": "faq", "items": []}
    pair = typed_chunks(records, {"checksum": "abc", "metadata": {"documentReviews": {"document": review}}})[-1]
    assert pair["metadata"]["embeddingText"] == "How do I recover?"
    assert "Answer: Restart the database." in pair["text"]


def test_procedures_do_not_cross_heading_boundary():
    records = [{"text": "1. Restart service.", "metadata": {"headings": ["Recovery"]}, "token_count": 3},
               {"text": "2. Check health.", "metadata": {"headings": ["Recovery"]}, "token_count": 3},
               {"text": "Delete temporary files.", "metadata": {"headings": ["Cleanup"]}, "token_count": 3}]
    review = {"status": "reviewed", "sourceChecksum": "abc", "documentSubtype": "runbook", "items": []}
    result = typed_chunks(records, {"checksum": "abc", "metadata": {"documentReviews": {"document": review}}})
    assert len(result) == 5
    assert "Check health" in result[3]["text"]
    assert "Delete" not in result[3]["text"]


def test_save_requires_all_decisions_and_scopes_repository_write():
    records, review = example()
    saved = []
    source = {"id": "id", "checksum": "abc"}
    service = DocumentReviewService(SimpleNamespace(_source=lambda sid, scope: source,
        repository=SimpleNamespace(save_document_review=lambda *args: saved.append(args))))
    service.records = lambda *args: records
    pending = deepcopy(review)
    pending["items"][0]["decision"] = "pending"
    with pytest.raises(ValueError): service.save("id", "team-a", pending)
    service.save("id", "team-a", review)
    assert saved[0][:3] == ("id", "team-a", "document")


def test_model_failure_returns_ordinary_review_without_proposals():
    records, review = example()
    service = DocumentReviewService(SimpleNamespace(text_client=SimpleNamespace(generate_text=lambda *args: "bad json"),
        _parse_ai_json=lambda value: __import__("json").loads(value)))
    service.preview = lambda *args: {**review, "passages": [{"passageId": "p", **records[0]}]}
    result = service.propose("id", "scope", "incident_report")
    assert result["items"] == []
    assert result["status"] == "unreviewed"


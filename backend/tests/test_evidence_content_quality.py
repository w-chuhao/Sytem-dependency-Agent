"""Regressions for noisy legacy chunks and coherent converted document evidence."""

from uuid import uuid4

import pytest

from backend.app.services.evidence.content_quality import EvidenceContentQuality
from backend.app.services.evidence.conversion.normalizer import DoclingNormalizer
from backend.app.services.evidence.document_processor import EvidenceDocumentProcessor
from backend.app.services.evidence.retrieval import EvidenceRetrievalService


ANNEX = "5 ANNEX A – SERVICE HIGH-LEVEL ARCHITECTURE"


@pytest.mark.parametrize("body", ["", "PAST INCIDENT REPORT", "1. Executive Summary", "6 Resolution"])
def test_legacy_heading_prefix_cannot_disguise_a_structure_only_chunk(body):
    assert EvidenceContentQuality.is_structural_only(f"{ANNEX} {body}", {"headings": [ANNEX]})


@pytest.mark.parametrize("text", [
    "Owner: Platform Operations", "Restart svc-03.", "STATUS: OK",
    "ALL SERVICES ARE OPERATIONAL", "Table 2, row 3: Time: 09:18; Event: Restart completed.",
])
def test_short_facts_and_labelled_table_events_are_kept(text):
    assert not EvidenceContentQuality.is_structural_only(text)
    assert not EvidenceContentQuality.is_context_only(text)


def converted_document(items):
    texts = [{"self_ref": f"#/texts/{i}", "label": "text", **item} for i, item in enumerate(items)]
    return {"body": {"children": [{"$ref": item["self_ref"]} for item in texts]}, "texts": texts}


def content_chunks(document, *, filename="runbook.docx"):
    result = DoclingNormalizer(EvidenceDocumentProcessor()).normalize(document, filename)
    return result, [chunk for chunk in result["chunks"] if chunk["metadata"].get("chunkType") != "document_profile"]


def test_mislabelled_report_sections_group_resolution_facts_with_full_provenance():
    result, chunks = content_chunks(converted_document([
        {"label": "section_header", "level": 1, "text": ANNEX},
        {"text": "PAST INCIDENT REPORT"},
        {"text": "6. Resolution"},
        {"text": "Rollback the retry threshold to three attempts."},
        {"text": "Restart svc-03 to clear its connection pool."},
        {"text": "Verify normal latency and success rates."},
        {"text": "Confirm stable operation for thirty minutes."},
        {"text": "7. Follow-up Actions"},
        {"text": "Add the scenario to the runbook."},
    ]))
    resolution = [chunk for chunk in chunks if "Rollback" in chunk["text"]]
    assert len(resolution) == 1
    assert all(fact in resolution[0]["text"] for fact in ["Restart svc-03", "Verify normal", "thirty minutes"])
    assert ANNEX not in resolution[0]["text"]
    assert resolution[0]["metadata"]["headings"] == [ANNEX, "PAST INCIDENT REPORT", "6. Resolution"]
    assert {p["elementRef"] for p in resolution[0]["metadata"]["provenance"]} == {
        "#/texts/3", "#/texts/4", "#/texts/5", "#/texts/6",
    }
    assert "Add the scenario" not in resolution[0]["text"]
    assert "PAST INCIDENT REPORT" in result["text"]


def test_isolated_dates_and_field_labels_join_their_adjacent_facts():
    _, chunks = content_chunks(converted_document([
        {"label": "section_header", "text": "Incident chronology", "level": 1},
        {"text": "21 August 2021"},
        {"text": "09:18:20"},
        {"text": "Restart completed; health checks returned OK."},
        {"text": "Owner:"},
        {"text": "Platform Operations"},
    ]))
    assert len(chunks) == 1
    assert "21 August 2021 09:18:20 Restart completed" in chunks[0]["text"]
    assert "Owner: Platform Operations" in chunks[0]["text"]


@pytest.mark.parametrize("filename, location", [("report.pdf", "pageNumbers"), ("slides.pptx", "slideNumbers")])
def test_prose_groups_do_not_cross_pdf_pages_or_slides(filename, location):
    _, chunks = content_chunks(converted_document([
        {"text": "First page operational fact.", "prov": [{"page_no": 1}]},
        {"text": "Second page operational fact.", "prov": [{"page_no": 2}]},
    ]), filename=filename)
    assert len(chunks) == 2
    assert [chunk["metadata"][location] for chunk in chunks] == [[1], [2]]


def test_chunk_overlap_starts_at_whole_words_and_respects_size():
    text = " ".join(f"operational{i}" for i in range(90))
    processor = EvidenceDocumentProcessor(40, 8)
    chunks = processor._conservative_chunks(text, "report.txt", {})
    assert len(chunks) > 1
    assert all(chunk.text.split()[0].startswith("operational") for chunk in chunks)
    assert all(len(chunk.text) <= 120 for chunk in chunks)
    assert set(text.split()) == {word for chunk in chunks for word in chunk.text.split()}


def test_splitter_prefers_a_complete_sentence_when_it_fits():
    sentence = "The service recovered after the retry threshold was restored."
    chunks = EvidenceDocumentProcessor(30, 5)._conservative_chunks(
        sentence + " " + "Monitoring continued for several minutes. " * 5, "report.txt", {},
    )
    assert chunks[0].text == sentence


def test_heading_noise_and_duplicates_do_not_displace_remaining_candidates():
    source, other_source = uuid4(), uuid4()

    def row(text, score, *, source_id=source, metadata=None):
        return {"id": uuid4(), "source_id": source_id, "chunk_text": text,
                "citation_label": "report section", "metadata": metadata or {},
                "semantic_score": 0.8, "lexical_score": 1, "fusion_score": score}

    fact = "Retry threshold restored to three attempts."
    rows = [
        row(f"{ANNEX} PAST INCIDENT REPORT", 0.04, metadata={"headings": [ANNEX]}),
        row(f"{ANNEX} 21 August 2021", 0.039, metadata={"headings": [ANNEX]}),
        row(f"{ANNEX} {fact}", 0.035, metadata={"headings": [ANNEX]}),
        row(fact, 0.034, metadata={"headings": [ANNEX]}),
        row("Owner: Platform Operations", 0.033),
        row(fact, 0.032, source_id=other_source),
        row("Restart svc-03.", 0.031),
    ]
    service = EvidenceRetrievalService(None, None, embedding_dimensions=2)
    results = service._rank(rows, "How was service restored?", fusion=True)
    assert [result["chunkId"] for result in results] == [str(row["id"]) for row in [rows[2], rows[4], rows[5], rows[6]]]
    assert results[0]["text"] == rows[2]["chunk_text"]
    assert results[0]["citation"] == "report section"
    assert str(rows[1]["id"]) in {result["chunkId"] for result in service._rank(rows, "What date?", fusion=True)}


def test_identical_actions_in_different_incident_sections_keep_their_citations():
    rows = [
        {"id": f"action-{section}", "source_id": "source", "chunk_text": "Restart svc-03.",
         "citation_label": section, "metadata": {"sectionId": section}, "semantic_score": 0.8, "lexical_score": 1}
        for section in ["incident-one", "incident-two"]
    ]
    results = EvidenceRetrievalService(None, None, embedding_dimensions=2)._rank(rows, "How was service restored?")
    assert [row["citation"] for row in results] == ["incident-one", "incident-two"]


def test_postgres_ranking_applies_the_same_body_filter():
    rows = [
        {"id": "heading", "source_id": "source", "chunk_text": f"{ANNEX} PAST INCIDENT REPORT",
         "citation_label": "report", "metadata": {"headings": [ANNEX]}, "semantic_score": 0.9, "lexical_score": 5},
        {"id": "action", "source_id": "source", "chunk_text": "Restart svc-03.",
         "citation_label": "report", "metadata": {}, "semantic_score": 0.8, "lexical_score": 2},
    ]
    results = EvidenceRetrievalService(None, None, embedding_dimensions=2)._rank(rows, "How was service restored?")
    assert [row["chunkId"] for row in results] == ["action"]

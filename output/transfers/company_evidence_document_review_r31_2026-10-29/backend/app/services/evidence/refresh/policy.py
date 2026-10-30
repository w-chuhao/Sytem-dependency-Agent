"""Processing fingerprints and conservative preservation of reviewed identities."""

import hashlib
import json
from pathlib import Path


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def code_digest(*paths):
    return digest([Path(path).read_text(encoding="utf-8-sig").replace("\r\n", "\n") for path in paths])


def versions(settings):
    """Only ingestion code/config changes invalidate chunks; ranking/prompts do not."""
    evidence = Path(__file__).resolve().parents[1]
    conversion = evidence / "conversion"
    extraction = digest({
        "engine": settings.evidence_conversion_engine,
        "backend": settings.docling_backend,
        "runtime": settings.docling_http_runtime,
        "version": settings.docling_python_version if settings.docling_backend == "python" else settings.docling_version,
        "languages": settings.docling_ocr_languages,
        "maxPages": settings.docling_max_pages,
        "threads": settings.docling_num_threads,
        "code": code_digest(conversion / "client.py", conversion / "local.py", conversion / "local_runner.py"),
    })
    chunking = digest({
        "code": code_digest(evidence / "document_processor.py", evidence / "content_quality.py",
                            conversion / "normalizer.py", evidence / "chunk_hierarchy.py", evidence / "document_review.py", Path(__file__)),
        "preparation": code_digest(Path(__file__).with_name("preparation.py")),
        "target": settings.evidence_chunk_token_target,
        "overlap": settings.evidence_chunk_token_overlap,
    })
    embedding = digest({"model": settings.ai_embedding_model, "dimensions": settings.ai_embedding_dimensions,
                        "endpoint": settings.ai_model_base_url})
    return {"extraction": extraction, "chunking": chunking, "embedding": embedding}


def action_for(source, current, *, reindex=False):
    previous = (source.get("metadata") or {}).get("ragRefresh") or {}
    from ..document_review import review_digest
    if reindex:
        return "reindex"
    if previous.get("documentReviewDigest") != review_digest(source) and (source.get("metadata") or {}).get("documentReviews"):
        return "rechunk"
    saved = previous.get("versions") or {}
    if any(saved.get(key) != current[key] for key in ("extraction", "chunking")):
        return "rechunk"
    if saved.get("embedding") != current["embedding"]:
        return "reembed"
    return "reindex" if previous.get("projectionPending") else "unchanged"


def chunk_identity(text, metadata):
    # Section numbers can shift after heading recovery. Physical provenance and
    # heading names must still match before an old citation ID can be retained.
    location = {key: metadata.get(key) or [] for key in (
        "headings", "pageNumbers", "slideNumbers", "tableNumbers", "provenance")}
    return digest({"text": text, "location": location, "kind": metadata.get("chunkType", ""), "embeddingText": metadata.get("embeddingText", "")})


def select_reviewed_chunks(document, source, old_document):
    """Map reviewed sections by original element references, never ordinal IDs."""
    selected = set((source.get("metadata") or {}).get("selectedSectionIds") or [])
    if not selected:
        return document["chunks"]
    if old_document is None:
        raise ValueError("Selected sections need their saved conversion artifact; source left unchanged.")
    sections = [s for s in old_document["sections"] if s["sectionId"] in selected]
    if {s["sectionId"] for s in sections} != selected:
        raise ValueError("A previously reviewed section is missing; source left unchanged.")
    allowed = {p.get("elementRef") for s in sections for p in s["metadata"].get("provenance", [])}
    allowed.discard(None)
    if not allowed:
        raise ValueError("Selected sections lack element provenance; manual review is required.")
    result = []
    for chunk in document["chunks"]:
        metadata = chunk.get("metadata") or {}
        if metadata.get("chunkType") == "document_profile":
            continue
        refs = {p.get("elementRef") for p in metadata.get("provenance", [])}
        refs.discard(None)
        if refs & allowed:
            if not refs <= allowed:
                raise ValueError("New chunk crosses a reviewed section boundary; manual review is required.")
            result.append(chunk)
    if not result:
        raise ValueError("Reviewed sections could not be matched to new chunks; source left unchanged.")
    return result

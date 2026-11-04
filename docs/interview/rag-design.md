# RAG design: ingestion, extraction, chunking, indexing, and retrieval

[Interview index](README.md)

This guide consolidates the original in-depth RAG material with the newer implementation examples. It keeps the conceptual explanations, sample records, detailed design choices, and end-to-end operational pipeline. The implemented document path combines Docling conversion or an explicitly selected native parser, normalized artifacts, OpenSearch hybrid retrieval, and authoritative Postgres/pgvector storage. The extended pipeline below adds generalized Silver/Gold lineage and live observability evidence as design work. For HTTP handlers and subsequent database/model calls, see the [evidence API scenarios](api-design-and-request-flows.md#path-4-evidence-upload-ingestion-and-retrieval-api).

## Application design

The current retrieval path is **OpenSearch-first when configured**, with BM25
and filtered Faiss HNSW vectors combined by backend RRF. Postgres rechecks
visibility, lifecycle, filters and citation text, and supplies the error-fallback
or explicitly selected comparison path. A successful empty OpenSearch search
does not trigger another engine. Optional exact-term boosts, Postgres RRF and
a bounded HTTP reranker adapter are implemented but default off. A dedicated
normalized identifier index and a qualified cross-encoder model are separate extensions.

`/api/evidence/search` is document-only. Shared `/api/knowledge/search` and
`searchKnowledge` add an independent active-memory projection. Direct
`recallLongTermMemory` still uses governed Postgres/pgvector recall. Child
passages are searchable/citeable; `getEvidenceContext` separately expands
bounded Postgres parent/neighbor context. Parents are not separate search hits.

The implementation has three distinct retained forms: original uploads,
normalized `.conversion.json` review artifacts, and authoritative Postgres
chunks/vectors with an OpenSearch projection. Older conversion artifacts are
not raw Docling documents. Bronze/Silver/Gold is a useful lifecycle model;
general extraction-run records, universal enriched representations, exact-term
indexes and live telemetry below remain extended architecture examples.

Company Docling runs under `/tmp` on Coder with persistent runtime records;
local Compose uses a converter service. Company MD/HTML/DOCX conversion was
demonstrated, while general PDF/OCR acceptance still needs approved models and
format-specific checks. Neither path trains Docling on uploaded documents.
Native extraction is a tested explicit engine alternative, not a silent fallback
after a failed Docling conversion.

The current [evaluator](rag-evaluator.md) is retrieval-only report v22, default
and maximum K=10, with literal coverage/answer rank and separate human/optional
AI precision. It does not generate an answer, search memory or expand parents.
Evaluate quality improvements on reviewed cases and inspect actual citations;
retrieval scores and full chat-answer correctness remain separate measures.

## Reviewed representations, ranking controls, and conversational retrieval

[Document review](../../backend/app/services/evidence/document_review.py) is now a
concrete ingestion feature. Supported subtypes include incident reports, FAQs,
runbooks, manuals, architecture documents and general documents. Optional model
proposals sample at most 12 passages across three batches, report coverage, and
require explicit accept/reject decisions. Checksums, passage digests and exact
quotations reject stale or unsupported reviews. Model failure leaves ordinary
source indexing usable; the proposals do not replace evidence or create memory.

Accepted fields/summaries embed their reviewed text while preserving source
quotations. FAQ pairs can embed the question and return both question and answer;
runbook/manual chunks preserve bounded procedure context. Original chunks remain.
This distinction matters in code: `metadata.get("embeddingText", text)` can differ
from the stored/cited source text. Saving an active-source review updates metadata;
company stored-document refresh regenerates indexed representations separately.
It adds no new SQL schema or OpenSearch mapping.

The [retrieval service](../../backend/app/services/evidence/retrieval.py) supports:

| Control | Actual behavior |
| --- | --- |
| Default Postgres ranking | Normalized semantic/full-text scoring with minimum-relevance checks |
| Optional Postgres RRF | Fuse semantic and lexical ranks; OpenSearch already uses its own RRF path |
| Optional exact boost | Match explicit technical/quoted identifiers and supplied system IDs against answer-bearing text; no inferred access filters |
| Optional HTTP reranker | Score hydrated, authorized, content-filtered and deduplicated candidates; retain deterministic order/backend on error |

[Defaults](../../backend/app/core/config.py) keep experiments off. The
[HTTP adapter](../../backend/app/services/evidence/reranking.py) bounds candidate
count, text size, response size and timeout, requires finite scores covering all
submitted passages, and requires HTTPS for credentials. It does not provision a
model or prove an improvement. Inspect `reranker=disabled/applied/fallback`,
latency and score margins, and compare one setting at a time.

[Conversation-aware retrieval](agent-design.md#how-follow-up-retrieval-and-evidence-coverage-work-today)
adds bounded query hints and structured source coverage inside the LangGraph
agent. The helper uses explicit follow-up/topic-change wording and nearest user
history; it is not a general multilingual model rewriter. The agent may select a
better standalone query. Coverage recovery chooses a registered missing-source
lookup under existing guards, not a mandatory parent-first sequence. Retrieval
and coverage hints never become evidence by themselves.

Report v22 can compare the configured ranking path for a reviewed standalone
query. It does not exercise the live conversation helper, `evidenceSufficiency`,
parent expansion, or the writer/verifier; see the
[evaluator boundary](rag-evaluator.md#testing-conversational-retrieval-and-coverage-separately).

## Content quality and stored-document refresh

Content processing improves two stages independently:

| Stage | Processing behavior | Existing documents |
| --- | --- | --- |
| Preparation/chunking | Group neighboring prose within section/page/slide boundaries; recover conventional headings; retain contributing references; keep labelled table rows; prefer sentence splits and whole-word overlap | Requires processing stored originals with the new pipeline |
| Retrieval | Filter heading/title/context-only fragments after recognized prefixes; retain short facts and explicit date/time answers; collapse exact same-location duplicates before final limit | Works on existing chunks after deploying the code |

Search text uses at most a local heading while full heading paths remain in
metadata. Grouping is bounded and conservative, not guaranteed semantic
coherence. Filtering uses the existing bounded candidate pool; it cannot repair
bad old embeddings or guarantee K valid passages. No schema/index mapping,
model-provider or reranker change is required for content quality.

Stored-document refresh adds the company operator entrypoint `python -m app.rag_refresh`. After its
one-time installation and backend/worker rebuild, routine commands are:

```bash
docker compose exec -T backend python -m app.rag_refresh --dry-run
docker compose exec -T backend python -m app.rag_refresh --apply
```

`--source-id` and `--scope-id` narrow selection. `--reindex --apply` only
reconciles the document search projection from existing Postgres chunks/vectors.
The command does not operate on the memory index or restart containers.

Refresh fingerprints extraction code/options, chunking code/budgets and embedding
model/endpoint/dimensions. The first run establishes a baseline per active
document; later identical completed sources skip. Chunk changes reuse stored-document refresh's raw
conversion cache when present; a first run may reconvert the saved original
because the earlier review artifact lacks raw Docling structure. Embedding-only
changes reuse chunk text. Cached successful vectors allow interrupted runs to
resume without repeating completed model calls.

Source IDs and confirmed associations remain. Exact unchanged text/location
retains chunk IDs and citation labels; changed chunks get new IDs. Ambiguous
reviewed sections and changed chunks with durable memory/promotion references
stop for review. Original review artifacts remain intact; this command does
not regenerate existing memory drafts. Private old-chunk snapshots are for
inspection, not an automatic database-restore mechanism.

Postgres replacement is transactional per source. Search reconciliation follows
a committed pending-projection checkpoint; errors remain retryable by rerunning
the same command. This is not atomic across Postgres and OpenSearch. Changed
vector dimensions still require a separate compatible schema/index migration.
An endpoint/model alias changed behind the same name cannot be detected from
configuration alone. See [Document refresh operations](../../handover/company/operations.md#understand-stored-document-refresh-and-handle-failures).

Re-uploading identical bytes while the source exists reuses the old source.
Projection/parent backfill does not re-chunk it. Routine refresh therefore uses
stored-source processing instead of clearing databases or repeatedly uploading.

## Repository code walkthrough: preparing and retrieving evidence

These examples show Docling preparation, authoritative Postgres evidence storage,
the configured OpenSearch path, and an explicitly labelled Postgres fallback.
Code excerpts omit surrounding setup where indicated. For
deployment and conversion limits, see the [Docling trial guide](../app/docling-trial.md).

### 0. Prepare PDF and DOCX uploads with Docling and the application normalizer

**DoclingNormalizer is custom application code**, defined in
[conversion/normalizer.py](../../backend/app/services/evidence/conversion/normalizer.py).
It is an ordinary Python class that adapts Docling's structured output into
the application's text, sections, chunks, and citation metadata. It is not an
additional Docling dependency or a trained model.

The current local Compose path uses Docling Serve in a separate CPU container.
The backend calls its conversion API through `DoclingClient`; the Docling
library and its pretrained conversion models run inside that service. Uploading
a document runs conversion, rather than training models on the uploaded file.

#### Upload, queue, and convert

In [EvidenceService.preview_upload](../../backend/app/services/evidence/service.py),
the backend validates the upload's size, nonempty content, and allowed format,
then checks its checksum for an existing reusable source. A new document using
the Docling engine is passed to `DocumentPreparationService.enqueue()`, which
saves the original file, creates a source and preparation job in Postgres, and
returns a `preparing` status. The UI polls while the evidence worker processes
the job.

The worker's preparation code makes these calls in
[conversion/preparation.py](../../backend/app/services/evidence/conversion/preparation.py):

```python
raw = DoclingClient(settings).convert(path, source["original_filename"])
document = DoclingNormalizer(service.document_processor).normalize(
    raw, source["original_filename"]
)
```

The first call converts the document. The second translates the result for
the application. Inside
[conversion/client.py](../../backend/app/services/evidence/conversion/client.py),
the request options are:

```python
options = {
    "from_formats": DOCUMENT_FORMATS[Path(filename).suffix.lower()],
    "to_formats": "json",
    "image_export_mode": "placeholder",
    "do_ocr": "true", "do_table_structure": "true",
    "abort_on_error": "true",
}
```

With the file opened as a binary stream, the HTTP client sends it to the service:

```python
response = client.post(
    "/v1/convert/file", data=options,
    files={"files": (filename, stream)}, headers=headers,
)
```

The client's base URL comes from `DOCLING_URL`, set to
`http://docling:5001` in local Compose. The extension allowlist maps `.pdf` to
`pdf` and `.docx` to `docx`; both use the same endpoint. The client requires a
successful conversion and a structured `document.json_content` response.
Partial conversion fails explicitly instead of becoming complete evidence.

| Format | Conversion and application handling |
| --- | --- |
| PDF | Docling extracts embedded text, analyzes page layout and tables, and can use OCR for scanned content. The normalizer retains available PDF page numbers and element provenance for citations. |
| DOCX | Docling reads the Word document's existing paragraphs, headings, and tables. The normalizer builds sections and retains heading and element references; it does not assign PDF-style page citations. |

OCR is enabled in the request, but ordinary DOCX text is read from the document's
structure. This configuration does not enable a vision-language model or imply
reliable interpretation of charts and diagrams.

#### Normalize and save a reviewable result

`DoclingNormalizer.normalize()` follows the document body's references in
reading order, skips page headers and footers, and tracks heading hierarchy.
It creates section identifiers, converts tables into header-labelled row text,
and calls the application's `_conservative_chunks()` helper shown below.
Chunks retain the filename, section ID, headings, available page numbers,
table numbers, and element provenance.

For example, a table with columns `System` and `Owner` can become:

```text
Table 1, row 2: System: Payment API; Owner: Team A
```

Retaining the column names makes the row meaningful when retrieved separately
from the rest of the table. Heading context is likewise included in chunk text.
Preparation also reads explicit DOCX or PDF document properties to enrich a
document-profile chunk; these reads do not perform a second text extraction.

The application saves the normalized result beside the original upload as a
`.conversion.json` artifact. It then proposes a category, related system IDs,
and reviewable sections, and finishes preparation with the source in `draft`
status. **Prepared documents remain unsearchable until confirmation and
successful indexing.**

#### Confirm, embed, index, and retrieve

```text
Upload and validate
-> save original file and queue preparation
-> Docling conversion
-> custom normalization into text, sections, and chunks
-> save conversion artifact and show review preview
-> user confirms systems and, where applicable, DOCX section selections
-> queue indexing and reuse saved conversion
-> embed included chunks and store text, vectors, metadata, and citations
-> mark source active for scoped hybrid retrieval
```

Confirmation records the user's choices and creates the indexing job. The
worker reads the saved artifact through `ConversionArtifacts.extract()`;
selected-section sources include only the selected sections' content chunks.
It does not reconvert the document for indexing. The embedding and storage
calls are shown in step 2 below, and retrieval is shown in step 3. Memory
drafting and promotion are separate, optional operations and can also reuse
the saved conversion.

The responsibility split is: **Docling extracts document content and structure;
the custom normalizer prepares application evidence; the backend owns review,
classification, embedding, storage, and retrieval.** Current OpenSearch and
parent/child behavior follows the implementation checkpoint above; later
observability/enrichment sections describe extended design. Native conversion is an explicit configuration
alternative, not a silent fallback after a failed Docling conversion.

### 1. Split extracted text into bounded, overlapping chunks

Source: [document_processor.py](../../backend/app/services/evidence/document_processor.py).
This is the current content quality splitter; the earlier word-boundary-only excerpt is superseded.

```python
def _conservative_chunks(self, text: str, filename: str, metadata: dict[str, Any]) -> list[EvidenceChunk]:
    """Bound chunks conservatively without a local tokenizer or model download."""
    if EvidenceContentQuality.is_structural_only(text, metadata):
        return []
    normalized = " ".join(str(text or "").split())
    if not normalized:
        return []
    target_chars = self.token_target * 3
    overlap_chars = self.token_overlap * 3
    chunks: list[EvidenceChunk] = []
    start = 0
    while start < len(normalized):
        end = min(len(normalized), start + target_chars)
        if end < len(normalized):
            # Prefer a complete sentence when it occupies at least half of
            # the available budget. Oversized sentences still split on words.
            sentences = list(re.finditer(r"[.!?][\"')\]]*\s+", normalized[start:end + 1]))
            boundary = start + sentences[-1].end() if sentences else 0
            if boundary - start >= target_chars // 2:
                end = min(boundary, end)
            else:
                boundary = normalized.rfind(" ", start, end + 1)
                if boundary > start:
                    end = boundary
        text_chunk = normalized[start:end].strip()
        if text_chunk:
            chunks.append(EvidenceChunk(text_chunk, self._approximate_token_count(text_chunk), {
                **metadata,
                "filename": filename,
            }))
        if end >= len(normalized):
            break
        next_start = max(start + 1, end - overlap_chars)
        # An overlap is context, not permission to start in the middle of a
        # word (for example "rvice was restored"). Retain the whole word.
        if next_start < end and next_start > 0 and not normalized[next_start - 1].isspace():
            word_start = normalized.rfind(" ", start, next_start) + 1
            if word_start > start:
                next_start = word_start
            else:
                word_end = normalized.find(" ", next_start, end + 1)
                next_start = word_end + 1 if word_end >= 0 else end
        start = next_start
    return chunks
```

The target is 150 approximate tokens with 20 overlap by default. Character
budgets use a factor of three rather than a model tokenizer. The splitter
prefers a sentence ending when it uses at least half the available budget,
otherwise splits on a word boundary; overlap is aligned to whole words.
Overlong sentences/tokens still need bounded splitting. The Docling normalizer
first groups neighboring prose within known section/page/slide boundaries,
then feeds this splitter. It retains every contributing element reference and
keeps labelled table rows separate. Parent/child construction is a later step,
not a synonym for overlapping chunks.

### 2. Embed chunks and preserve their source and citation

Source: [backend/app/services/evidence/service.py](../../backend/app/services/evidence/service.py). Excerpt from the surrounding class or function.

```python
embedding = self.embedding_client.embed_text(metadata.get("embeddingText", text), "evidence chunk embedding")
expected_dimensions = int(getattr(self.settings, "ai_embedding_dimensions", 768))
if len(embedding) != expected_dimensions:
    raise RuntimeError(f"Evidence embedding must contain {expected_dimensions} dimensions; received {len(embedding)}.")
citation = self._citation_label(source["original_filename"], index, metadata)
chunks.append({"id": uuid4(), "source_id": source["id"], "chunk_index": index, "chunk_text": text, "citation_label": citation, "token_count": token_count, "metadata": metadata, "embedding_provider": "configured", "embedding_model": self.settings.ai_embedding_model, "embedding": embedding})
```

After the loop, the same service stores the batch and completes the job:

```python
parents = EvidenceChunkHierarchy().build(UUID(str(source["id"])), chunks)
self.repository.insert_chunk_parents(parents)
self.repository.insert_chunks(chunks)
self.repository.finish_indexing(source["id"], job["id"], len(extracted["rows"]), len(chunks))
try_index_completed_source(self.repository, self.settings, source["id"])
```

This excerpt sits inside the ingestion job's loop over extracted chunks. An **embedding** is the numerical representation used for semantic matching. The service checks its dimension before storage so vectors match the configured database schema. Each record stores the original text, source ID, metadata, embedding model, and citation label; the vector supplements the evidence rather than replacing it.

After inserting chunks, the service marks the job completed and the source active. Retrieval restricts candidates to active sources. Keeping source identity and citation data beside the vector lets the eventual answer point back to inspectable evidence.

### 3. Retrieve semantic and lexical candidates within a bounded scope

**Configured primary path:** `EvidenceRetrievalService._search_opensearch()`
asks `OpenSearchEvidenceIndex.search_candidates()` for BM25/vector candidates,
hydrates their IDs through `repository.active_chunks_by_ids(...)`, then applies
RRF-order mapping and content-quality filters. The candidate pool is bounded
with `max(20, limit * 4)`. See [retrieval.py](../../backend/app/services/evidence/retrieval.py)
and [opensearch_trial.py](../../backend/app/services/evidence/opensearch_trial.py).

**Postgres fallback/comparison path:** the SQL and weighted-ranking excerpt
below applies when Postgres is explicitly selected or OpenSearch requests fail.
It is not the BM25/RRF implementation.

Source: [backend/app/services/evidence/retrieval.py](../../backend/app/services/evidence/retrieval.py). Excerpt from the surrounding class or function.

```python
normalized_filters = self._normalize_filters(filters)
intent = EvidenceRetrievalIntent.build(normalized_query, system_ids or [], normalized_filters, source_id)
bounded_limit = max(1, min(20, int(limit or self.default_limit)))
embedding = self.embedding_client.embed_text(normalized_query, "evidence retrieval query")
if len(embedding) != self.embedding_dimensions:
    raise RuntimeError(f"Evidence retrieval requires {self.embedding_dimensions}-dimension embeddings; received {len(embedding)}.")
settings = get_settings()
use_opensearch = settings.evidence_search_backend == "opensearch" or (
    settings.evidence_search_backend == "auto" and bool(settings.opensearch_url)
)
if use_opensearch:
    try:
        results = self._search_opensearch(
            normalized_query, embedding, scope_id, list(intent.system_ids), source_id,
            normalized_filters, bounded_limit,
        )
        self.last_search_backend = "opensearch"
        return self._finish_ranking(results, intent, bounded_limit)
    except Exception:
        logger.exception("OpenSearch evidence search failed; using Postgres fallback")
self.last_search_backend = "postgres"
candidates = self.repository.search_hybrid_chunks(
    scope_id=scope_id,
    query=normalized_query,
    embedding=embedding,
    system_ids=list(intent.system_ids),
    source_id=source_id,
    filters=normalized_filters,
    candidate_limit=self._candidate_limit(bounded_limit),
)
use_rrf = getattr(settings, "evidence_ranking_method", "legacy") == "rrf"
if use_rrf:
    candidates = self._fuse_candidates(candidates)
ranked = self._rank(candidates, normalized_query, fusion=use_rrf, minimum_relevance=True)
return self._finish_ranking(ranked, intent, bounded_limit)
```

The query is embedded with the same configured vector dimension. `scope_id`, system IDs, optional source ID, and allowlisted metadata filters narrow the search. The service requests more candidates than it will return, then ranks and truncates them to a limit capped at 20.

The repository owns parameterized SQL. Its semantic branch uses pgvector cosine distance (`<=>` on stored `halfvec` embeddings); its lexical branch uses Postgres full-text search (`websearch_to_tsquery` and `ts_rank_cd`). It merges candidates from both branches before service ranking; see [evidence_repository.py](../../backend/app/repositories/evidence_repository.py).

**Semantic retrieval** helps with paraphrases; **lexical retrieval** helps with exact names and error strings. The default Postgres branch normalizes scores within its candidate set and
weights semantic score at 0.6 and lexical score at 0.4, with a profile bonus for
explicit profile questions. The optional Postgres RRF and OpenSearch fusion
branches use fused ranks instead; final exact boosts and reranking are separate. These are ranking heuristics, not probabilities that an answer is correct.

### 4. Reject weak matches and return citeable evidence

Source: [backend/app/services/evidence/retrieval.py](../../backend/app/services/evidence/retrieval.py). Excerpt from the surrounding class or function.

```python
def _has_minimum_relevance(self, semantic: float, lexical: float) -> bool:
    """Reject candidates with neither an exact-term match nor a usable semantic match."""
    return lexical > 0 or semantic >= self.MINIMUM_SEMANTIC_SCORE
```

The Postgres minimum-relevance gate uses semantic score `0.30`; a positive
lexical score also passes it. The OpenSearch fusion branch does not apply this
Postgres-only threshold. Ranking additionally excludes structural-only chunks and profile chunks when the question does not ask for profile facts. These checks reduce irrelevant context, but they do not establish that a passage fully answers the question.

Results contain text, `chunkId`, `sourceId`, citation, filename, page/section metadata, and score diagnostics. The agent's evidence-search tool can collect them for the writer and verifier. Retrieval supplies candidate support; generation and verification must still keep claims within that support.

**How to explain it in an interview:** "I preserve extracted text and provenance, split it into bounded overlapping chunks, embed it, and store both vectors and citations. At question time I combine scoped semantic and full-text retrieval, filter weak matches, and give the agent evidence it can cite and verify."

## Contents

- [Application design](#application-design)
- [Reviewed representations, ranking controls, and conversational retrieval](#reviewed-representations-ranking-controls-and-conversational-retrieval)
- [Content quality and stored-document refresh](#content-quality-and-stored-document-refresh)
- [RAG evaluator](rag-evaluator.md)

- [Repository code walkthrough: preparing and retrieving evidence](#repository-code-walkthrough-preparing-and-retrieving-evidence)
- [RAG explained from first principles](#rag-explained-from-first-principles)
  - [Interview lens: RAG is a knowledge lifecycle, not a vector database](#interview-lens-rag-is-a-knowledge-lifecycle-not-a-vector-database)
  - [What RAG is](#what-rag-is)
  - [RAG is more than embeddings](#rag-is-more-than-embeddings)
  - [Two knowledge paths in the product](#two-knowledge-paths-in-the-product)
- [RAG pipeline at a glance](#rag-pipeline-at-a-glance)
  - [Ingestion strategy](#ingestion-strategy)
  - [Bronze, Silver, and Gold](#bronze-silver-and-gold)
  - [Extraction strategy: create faithful Silver evidence](#extraction-strategy-create-faithful-silver-evidence)
    - [Docling conversion layer](#docling-conversion-layer)
      - [Native parser limitations](#why-the-earlier-native-converters-were-not-enough)
      - [What Docling is](#what-docling-actually-is)
      - [How it addresses extraction problems](#how-docling-addresses-the-extraction-problems)
      - [Python library example](#option-a-call-docling-as-a-python-library)
      - [Hugging Face: weights versus remote inference](#how-hugging-face-fits-model-storage-is-not-remote-inference)
      - [Offline model bundle](#option-b-prefetch-weights-and-run-the-library-offline)
      - [Self-hosted Docling Serve and HTTP client](#option-c-self-host-docling-serve-and-call-its-http-api)
      - [Deployment choice and interview answer](#choosing-the-deployment-boundary-and-explaining-it-in-an-interview)
  - [Enrichment strategy: create retrieval-ready Gold knowledge](#enrichment-strategy-create-retrieval-ready-gold-knowledge)
  - [Chunking strategy](#chunking-strategy)
  - [Embedding strategy](#embedding-strategy)
  - [Indexing strategy](#indexing-strategy)
  - [Hybrid retrieval strategy](#hybrid-retrieval-strategy)
  - [Answer generation, citations, and verification](#answer-generation-citations-and-verification)
  - [From evidence to long-term memory](#from-evidence-to-long-term-memory)
- [The complete operational RAG pipeline](#the-complete-operational-rag-pipeline)
  - [Step 1: collect trustworthy sources](#step-1-collect-trustworthy-sources)
  - [Step 2: preserve Bronze evidence](#step-2-preserve-bronze-evidence)
  - [Step 3: create Silver evidence](#step-3-create-silver-evidence)
  - [Step 4: create Gold retrieval knowledge](#step-4-create-gold-retrieval-knowledge)
  - [Step 5: extract and enrich without losing trust](#step-5-extract-and-enrich-without-losing-trust)
  - [Step 6: use source-aware chunking](#step-6-use-source-aware-chunking)
  - [Step 7: generate embeddings and indexes](#step-7-generate-embeddings-and-indexes)
  - [Step 8: retrieve evidence with graph-scoped hybrid search](#step-8-retrieve-evidence-with-graph-scoped-hybrid-search)
  - [Step 9: let the agent gather evidence, not guess](#step-9-let-the-agent-gather-evidence-not-guess)
  - [Step 10: compose a grounded answer](#step-10-compose-a-grounded-answer)
  - [Step 11: promote durable learning carefully](#step-11-promote-durable-learning-carefully)
  - [Step 12: evaluate, monitor, and improve the whole pipeline](#step-12-evaluate-monitor-and-improve-the-whole-pipeline)
  - [Step 13: use current observability signals responsibly](#step-13-use-current-observability-signals-responsibly)
  - [The core RAG philosophy](#the-core-rag-philosophy)
- [Interview-ready explanations and glossary](#interview-ready-explanations-and-glossary)
  - [Why use RAG instead of only model memory?](#why-use-rag-instead-of-only-model-memory)
  - [What is hybrid retrieval?](#what-is-hybrid-retrieval)
  - [How do you make a multi-turn RAG conversation reliable?](#how-do-you-make-a-multi-turn-rag-conversation-reliable)
  - [How do you know whether RAG is improving?](#how-do-you-know-whether-rag-is-improving)
  - [What are Bronze, Silver, and Gold?](#what-are-bronze-silver-and-gold)
  - [Why do chunks need overlap?](#why-do-chunks-need-overlap)
- [Continue reading](#continue-reading)

## RAG explained from first principles

### Interview lens: RAG is a knowledge lifecycle, not a vector database

The clearest interview explanation is:

> RAG is the system that turns changing source material into answers a user can inspect. It preserves the source, prepares it for search, retrieves the right evidence for a question, and constrains generation to what that evidence supports.

This framing is stronger than saying “I used embeddings.” Embeddings solve only one matching problem. A production-quality RAG design also answers: Which source is trustworthy? Is it current? How was it extracted? Which exact passage supports the answer? What happens when retrieval is weak? How do we measure whether a change made the system better?

The full lifecycle is therefore:

```text
source governance
-> ingestion and provenance
-> document-aware preparation
-> lexical, semantic, and metadata indexes
-> context-aware retrieval
-> evidence-grounded generation
-> verification, evaluation, and human feedback
```

### What RAG is

RAG means Retrieval-Augmented Generation.

Instead of asking a model to answer only from its general training, the system first retrieves relevant project knowledge, then gives that bounded evidence to the model to answer from.

```text
question
-> find relevant evidence
-> give evidence to the model
-> generate a cited answer
```

RAG is valuable for this platform because operational knowledge changes. Runbooks change, services are renamed, incident reports accumulate, and a current investigation needs references that the user can inspect.

### RAG is more than embeddings

An embedding is a numerical representation of meaning. It helps find text that is semantically similar to a question. But embeddings alone do not solve the product problem.

A reliable RAG system also needs:

- source ownership and visibility;
- ingestion and extraction;
- document version and lifecycle handling;
- chunking that keeps evidence citeable;
- exact keyword retrieval for IDs and error codes;
- vector retrieval for semantic similarity;
- metadata filters for system, time, environment, and source type;
- answer grounding and citations;
- evaluation to prove that a change helped;
- human review before raw evidence becomes trusted institutional memory.

The architecture treats RAG as an evidence pipeline, not as “put documents into a vector database.”

### Two knowledge paths in the product

The platform uses two related but distinct retrieval paths.

#### Evidence RAG

Evidence RAG retrieves original or extracted operational material: uploaded reports, runbooks, incident summaries, deployment notes, tickets, and bounded log or metric summaries. It should return citations because the source itself matters.

#### Long-term memory retrieval

Long-term memory stores compact, reviewed lessons such as a failure pattern, resolution note, or investigation summary. It is faster to reuse than a whole report, but it remains historical context. It should point back to supporting evidence where possible.

The distinction prevents an accidental shortcut: a compact memory can guide the investigation, while original evidence remains available for verification.

## RAG pipeline at a glance

This section introduces the extended design before explaining each stage. The
implemented subset is described above. General extraction-run lineage, automated
quality-based parser escalation, live telemetry and production authorization are
not implied by the diagrams below. Reviewed document representations, bounded
query hints and coverage recovery are implemented subsets of that broader design.

The RAG pipeline combines staged Bronze/Silver/Gold ingestion, source-specific chunking, hybrid retrieval, measured evaluation, and observability evidence.

```text
Operational documents, incident reports, tickets, logs, metrics, deployments
-> Bronze: preserve raw source and immutable reference
-> Silver: extract, normalize, classify, and attach provenance
-> Gold: create searchable chunks, embeddings, summaries, and labels
-> hybrid retrieval: filters + keyword + vector + reranking
-> LangGraph evidence gathering and answer synthesis
-> claim verification, citations, review, and feedback
-> approved long-term memory for future investigations
```

### Ingestion strategy

Ingestion means turning external knowledge into trustworthy, searchable application evidence.

The system should not directly index every uploaded file. It should treat ingestion as a durable job with stages, status, counts, retryable failures, and source references. This makes the process observable and recoverable.

```text
validate source
-> record source identity
-> extract text and structure
-> normalize metadata and system references
-> enrich only where useful
-> chunk the content
-> generate embeddings
-> index for lexical and semantic search
-> mark source active, partially processed, or failed
```

The evidence path records a durable ingestion job. Workers perform the explicitly configured Docling or supported native extraction,
bounded document enrichment, embedding, and indexing outside the upload request.
A failed Docling/OCR request is not silently retried as incomplete native text. All conversion paths use the same job contract rather than making the browser wait for model-heavy document processing.

Large documents are processed asynchronously. The user receives a job ID and sees progress rather than waiting for OCR, embeddings, or summaries in a single HTTP request.

#### Ingestion workflow and storage code

The ingestion job coordinates document conversion, traceable extraction, retrieval preparation, and search projection. Native extraction is a lightweight branch of the same pipeline, not a separate evidence lifecycle.

```text
upload + source metadata
-> persisted evidence source and queued job
-> worker reads the stored file
-> Docling/OCR/layout conversion or pypdf/python-docx fallback
-> explicit Silver elements, structure, locations, and warnings
-> source-aware parent-child Gold chunks and element lineage
-> backend embedding call
-> Postgres source/chunk records and governed lifecycle
-> generated tsvector + GIN full-text fallback index
-> halfvec embedding + HNSW cosine fallback index
-> rebuildable OpenSearch lexical/vector/metadata projection
-> active source available to graph-scoped hybrid retrieval
```

The following repository excerpt from `backend/app/services/evidence/service.py` illustrates the chunk embedding and Postgres persistence branch. Conversion and enrichment adapters retain Silver elements, parent-child links, and the rebuildable OpenSearch projection; this excerpt focuses on the embedding and storage boundary:

```python
extracted = self._extract(category, suffix, content, filename, selected_sections)
self.repository.update_job(job["id"], "embedding")

for index, record in enumerate(extracted["chunks"]):
    embedding = self.embedding_client.embed_text(
        record["text"],
        "evidence chunk embedding",
    )
    chunks.append({
        "source_id": source["id"],
        "chunk_index": index,
        "chunk_text": record["text"],
        "metadata": record["metadata"],
        "embedding": embedding,
    })

self.repository.insert_chunks(chunks)
self.repository.update_job(job["id"], "indexing", status="completed")
self.repository.set_source_status(source["id"], "active")
```

The ingestion service validates vector dimensions, builds citation labels, records counts, and moves failures into explicit failed job/source states. That is the production lesson: ingestion is not just “split text and call an embedding model”; it is a governed state machine with lineage and failure handling.

### Bronze, Silver, and Gold

Bronze/Silver/Gold is a way to manage data quality and lineage. It does not mean “three copies of the same document.” Each layer has a different purpose.

Think of the layers like processing an incident report:

- **Bronze is the original evidence.** It is the unopened original package.
- **Silver is the cleaned, structured version.** It is the package contents unpacked and clearly labelled.
- **Gold is the search-ready version used by the AI.** It is a set of index cards that helps the system find the right evidence quickly.

Suppose someone uploads `payment-outage.pdf`:

| Layer | Simple example |
| --- | --- |
| Bronze | The exact original PDF, plus its filename, checksum, uploader, upload time, visibility, lifecycle status, and storage location. |
| Silver | Extracted text such as “Payment API returned 504 errors,” with page 3, the heading `Root Cause`, incident time, and system ID `payment-api`. |
| Gold | A searchable chunk such as “The outage was caused by database connection-pool exhaustion,” with lexical and vector representations and a citation back to page 3 of the PDF. |

#### Bronze: raw, original, reproducible

Bronze stores the original source or an immutable reference to it. Examples include an uploaded runbook, incident export, deployment note, log-query reference, or metrics-query reference.

Bronze should preserve:

- original filename and source ID;
- checksum or version identity;
- upload or collection time;
- storage URI or source query reference;
- source owner, visibility, and lifecycle status.

Why it matters: if extraction improves later, the system can reprocess the source. If an answer is challenged, the team can inspect what the source originally said. If a parser fails, the raw source has not been lost.

#### Silver: extracted, normalized, traceable

Silver converts raw input into consistent, model-independent information. It may contain extracted text, headings, pages, tables, timestamps, system IDs, document type, environment, severity, and source references.

For a PDF, Silver can preserve page numbers and layout structure. For a DOCX, it can preserve heading paths and tables. For an incident report, it can identify summary, symptoms, impact, root cause, resolution, and affected systems. For logs and metrics, it should preserve compact findings and the query/time window rather than copying a raw firehose into the application database.

Why it matters: Silver creates stable provenance. Later enrichment can change, but the extracted evidence remains inspectable.

#### Gold: retrieval-ready knowledge

Gold contains records optimized for finding and using information:

- source-aware chunks;
- vector embeddings;
- lexical search representations;
- short summaries and labels;
- normalized system associations;
- citations and source pointers;
- parent-child chunk relationships;
- authority, freshness, version, and lifecycle metadata.

Gold is where retrieval becomes fast and precise. However, Gold should never sever its link to Bronze and Silver. A retrieved chunk must still lead the user back to a source and location.

#### Sample records for one incident report

These shortened records show the conceptual data shape. Production records may use different field names, and an embedding contains many more numbers than the abbreviated example.

Bronze preserves the original file and the metadata needed to identify, govern, locate, and reprocess it:

```json
{
  "sourceId": "source-123",
  "originalFilename": "payment-outage.pdf",
  "contentType": "application/pdf",
  "checksum": "sha256:a7f6c9...",
  "storageUri": "evidence://uploads/source-123.pdf",
  "uploadedAt": "2026-09-22T10:30:00Z",
  "uploadedBy": "user-42",
  "scopeId": "default-team",
  "category": "incident_report",
  "status": "active"
}
```

Silver preserves a stable, model-independent extraction with its location and normalized identifiers:

```json
{
  "sourceId": "source-123",
  "extractionId": "extraction-456",
  "text": "Payment API returned 504 errors during checkout.",
  "pageNumber": 3,
  "headingPath": ["Incident Review", "Root Cause"],
  "incidentTime": "2026-09-21T14:05:00Z",
  "systemIds": ["payment-api"],
  "documentType": "incident_report",
  "extractorVersion": "document-processor-v2"
}
```

Gold turns that traceable extraction into a retrieval unit optimized for search and citation:

```json
{
  "chunkId": "chunk-789",
  "sourceId": "source-123",
  "extractionId": "extraction-456",
  "chunkText": "The outage was caused by database connection-pool exhaustion.",
  "systemIds": ["payment-api"],
  "labels": ["504", "connection-pool", "root-cause"],
  "embeddingModel": "configured-embedding-model",
  "embedding": [0.021, -0.184, 0.337],
  "citation": {
    "filename": "payment-outage.pdf",
    "pageNumber": 3,
    "heading": "Root Cause"
  },
  "status": "active"
}
```

#### How the layers fan out

The complete RAG pipeline uses one-to-many lineage. One Bronze source can produce several Silver extraction records, and each Silver page or section can produce several Gold retrieval chunks:

```text
1 Bronze source
    ├── Silver page or section 1
    │      ├── Gold chunk 1
    │      └── Gold chunk 2
    └── Silver page or section 2
           ├── Gold chunk 3
           └── Gold chunk 4
```

The same lineage can be shown with the document structure and the Gold
parent-child retrieval hierarchy made explicit:

```text
Bronze source
payment-outage.pdf
│
├── immutable original bytes
├── checksum
└── source identity
    │
    ▼
Silver extraction
│
├── document
│   ├── section
│   │   ├── paragraph
│   │   ├── list
│   │   └── table
│   └── section
│       ├── paragraph
│       └── figure
│
└── faithful source locations
    │
    ▼
Gold retrieval hierarchy
│
├── document summary chunk
│
├── section parent chunk
│   ├── focused child chunk
│   ├── focused child chunk
│   └── table-row child chunk
│
└── section parent chunk
    ├── procedure-step child chunk
    └── procedure-step child chunk
```

Parent-child chunking belongs to Gold. A Silver section may provide the source
material for a Gold parent chunk, but the two records have different jobs:
Silver preserves the faithful extracted structure, while the Gold parent and
child chunks add retrieval-specific text, indexes, embeddings, metadata, and
links for context expansion. Every Gold chunk still points back to the Silver
elements and ultimately to the Bronze source.

This is primarily **row fan-out**, not column fan-out:

```text
Bronze: one governed source record
Silver: potentially many extracted page, section, table, or signal records
Gold: potentially many retrieval chunks and enrichment records
```

The number of records does not have to increase at every layer. The pipeline may discard empty extractions, merge related Silver units, or create parent and child Gold chunks according to the source-specific chunking strategy. The important property is traceable lineage, not a guaranteed record count: every Silver record keeps its Bronze `sourceId`, and every Gold record keeps both its source identity and the Silver extraction or source location from which it was derived.

Gold also does not need more database columns than Silver. The layers keep different fields because they serve different purposes:

- **Silver emphasizes faithful extraction:** text, pages, headings, tables, timestamps, system IDs, and source locations.
- **Gold emphasizes retrieval:** chunks, lexical indexes, embeddings, labels, summaries, system associations, parent-child context, and citations.

Gold is therefore not automatically more accurate than Silver. Silver stays closer to the extracted evidence, while Gold is more focused and optimized for finding that evidence. A Gold chunk is trustworthy only when it can be traced back through Silver to the Bronze source.

### Extraction strategy: create faithful Silver evidence

Extraction answers a narrow question: **what information is actually present in the source, and where is it located?** Its output should be model-independent Silver evidence that can be inspected, reprocessed, and cited before optional AI interpretation is added.

#### Extraction flow

The architecture uses the least expensive reliable extraction path for each source, then escalates only when the source requires richer understanding:

```text
inspect file type and source metadata
-> preserve the Bronze source and checksum
-> attempt native structure/text extraction
-> measure whether usable text and structure were recovered
-> apply OCR or layout analysis only where needed
-> identify ordered document elements and their locations
-> normalize them into typed Silver records
-> record extraction method, version, warnings, and provenance
```

This staged approach avoids sending every clean DOCX or searchable PDF through an expensive vision model. It also avoids the opposite failure: treating a scanned or visually complex document as if plain text extraction were sufficient.

#### Recognizing different forms of information

The extractor should not treat a page as one undifferentiated string. It should recognize typed elements while retaining their relationship to the original page or document structure.

For every element, the pipeline performs three connected operations:

1. **Identify it:** determine whether the region is a paragraph, heading, list, table, figure, chart, code block, formula, header, or footer.
2. **Normalize it into Silver:** preserve its content, element type, hierarchy, reading order, page or bounding box, extraction method, and link to the Bronze source.
3. **Make it searchable in Gold:** produce suitable chunk text, exact-search terms, an embedding when semantic search is useful, filterable metadata, and a citation back to the Silver element.

The search representation is allowed to differ from the visual representation. For example, a table remains a structured table in Silver, but Gold may also contain header-aware row text so that a user can search for a value without losing which column it belonged to.

- **Paragraph text**
    - **Recognition:** Prefer native DOCX structure or the PDF text layer. Use OCR when characters exist only as pixels or the embedded text is unusable.
    - **Normalize in Silver:** Store the exact text, page number, bounding region when available, heading path, reading-order position, language, and extraction method.
    - **Make searchable in Gold:** Create a paragraph or section-aware chunk, add the heading and relevant system IDs to its search text, generate an embedding, index exact terms through full-text search, and retain a citation to the paragraph location.

- **Titles and headings**
    - **Recognition:** Use native heading styles first. For PDFs, combine layout position, font characteristics, numbering, bookmarks, and layout classification.
    - **Normalize in Silver:** Store the heading text, level, section path, parent section, page number, and references to the body elements governed by it.
    - **Make searchable in Gold:** Use the heading as parent context and filterable section metadata. Include it in descendant chunk text and embeddings so a query for `Root Cause`, `Rollback`, or `Payment Recovery` retrieves the content beneath that heading rather than an isolated title.

- **Lists and procedures**
    - **Recognition:** Detect native list structure or repeated bullets and numbering while preserving item order and nesting.
    - **Normalize in Silver:** Store each item with its sequence number, nesting level, governing heading, parent list, and source location.
    - **Make searchable in Gold:** Create a parent procedure chunk plus focused child chunks for individual steps or small step groups. Index command names and configuration keys lexically, embed the step text semantically, and retain step order so retrieval can expand to the complete procedure.

- **Tables**
    - **Recognition:** For DOCX, read the native rows, columns, headers, merged cells, and captions. For PDFs or images, detect the table region and reconstruct its grid instead of concatenating cells as prose.
    - **Normalize in Silver:** Store the table ID, caption, headers, rows, cell coordinates and spans, page number, bounding box, footnotes, and links from each cell to its row and column headers.
    - **Make searchable in Gold:** Produce several complementary views: a table-level summary, a header-aware text serialization, and row or row-group chunks such as `System: payment-api | Error code: 504 | Status: degraded`. Index exact cell values and identifiers lexically, embed meaningful row text, and keep the table, row, page, and caption citation on every result.

- **Images and figures**
    - **Recognition:** Detect picture or figure regions, retain the original crop or reference, associate nearby captions and surrounding sections, and classify the image type before optional interpretation.
    - **Normalize in Silver:** Store the figure ID, type such as diagram, chart, screenshot, or photograph, page number, bounding box, caption, surrounding heading, OCR text when present, and an immutable link to the original pixels.
    - **Make searchable in Gold:** Combine the human caption, nearby section context, extracted visible text, and an explicitly labelled generated description into a figure chunk. Index visible labels lexically, embed the description for semantic retrieval, and return the original image crop or page region as the citation.

- **Charts**
    - **Recognition:** Preserve the chart as a figure first. When an approved chart extractor can reliably recover labels, legends, axes, and values, store them as derived structured data with confidence and provenance.
    - **Normalize in Silver:** Store the chart image reference, title, axes, units, legend text, extracted series or values, page location, extraction method, confidence, and warnings.
    - **Make searchable in Gold:** Build searchable text from the title, axis labels, legends, time range, notable values, and a bounded chart summary. Keep structured numeric values separately for deterministic filtering or aggregation; do not replace the chart with a model summary or embed a large raw time series as prose.

- **Architecture diagrams**
    - **Recognition:** Preserve the image and nearby explanation. A vision model may propose a searchable description of visible systems and connections, but it must not silently create authoritative Neo4j dependencies.
    - **Normalize in Silver:** Store the figure reference, visible labels, generated description marked as derived, mentioned candidate systems, page and section citation, extraction/model version, and review status.
    - **Make searchable in Gold:** Index the visible system names and labels for exact retrieval, embed the derived description for conceptual queries, and filter by confirmed `systemId` associations. Return the diagram and source page with the result. Any detected connection remains document evidence until a controlled process validates it against Neo4j.

- **Headers and footers**
    - **Recognition:** Use native document roles or repeated-position and layout patterns to separate page furniture from the main content.
    - **Normalize in Silver:** Retain page position and provenance when the content contains useful document identity, classification, version, or date information.
    - **Make searchable in Gold:** Promote useful document-level values into source metadata and filters, but exclude repeated boilerplate from ordinary chunks or heavily down-weight it so every page does not produce the same noisy search hit.

- **Code and formulas**
    - **Recognition:** Detect dedicated blocks or layout regions instead of mixing them into ordinary prose. Use specialist recognition when the corpus requires it.
    - **Normalize in Silver:** Store exact code-block text or a structured formula, language or type when known, whitespace and line order where meaningful, page and section location, and extraction provenance.
    - **Make searchable in Gold:** Index exact commands, function names, configuration keys, error strings, and formula symbols lexically. Pair the original block with surrounding explanatory text for semantic embedding, while citing the exact source block rather than only a generated explanation.

- **Reading order and document structure**
    - Reading order is as important as character recognition. Correct words in the wrong order can corrupt a procedure or table.
    - **Normalize in Silver:** Preserve a hierarchy such as `document -> section -> paragraph/list/table/figure`, parent and child element IDs, reading-order positions, adjacency, and page coordinates where available.
    - **Make searchable in Gold:** Use the hierarchy to build parent and child chunks. Retrieve the focused child first, then fetch its parent section or adjacent window when more context is needed, while keeping the child's precise citation.
    - Produce explicit warnings for empty pages, uncertain ordering, failed OCR regions, and partially reconstructed tables rather than allowing them to disappear silently.

##### Common searchable record produced from the elements

Regardless of element type, Gold records follow one retrieval contract:

```text
source_id and chunk_id       -> stable lineage and citation
chunk_text                   -> text returned to the retriever and answer model
search_tsvector              -> exact/full-text search in Postgres
embedding                    -> semantic similarity through pgvector
system_ids                   -> graph-scoped filtering
source_type/document_type    -> runbook, incident, ticket, profile, and so on
environment/severity/status  -> deterministic metadata filters
version/effective dates      -> freshness and lifecycle filtering
section/page/table/figure    -> precise source window
parent_chunk_id              -> bounded context expansion
visibility_scope             -> access control before ranking
```

Postgres stores authoritative source/chunk records with full-text and `pgvector` indexes. OpenSearch stores a rebuildable search projection of the same logical contract with lexical fields, vector fields, metadata filters, and source pointers. The retrieval service remains the stable backend boundary, so LangGraph asks for operational evidence without depending on which search engine stores the Gold projection.

#### Docling conversion layer

[Docling](https://github.com/docling-project/docling) is the document-understanding layer. Native `pypdf` and `python-docx` extraction remains available as a lightweight fallback for text-based PDF pages and DOCX paragraphs, headings, and native tables. Docling was chosen because it represents text, tables, pictures, document hierarchy, layout bounding boxes, reading order, and provenance in a unified `DoclingDocument`. Its PDF pipeline also offers OCR, layout detection, table-structure recognition, picture classification or description, and structured exports. It improves the pipeline in several concrete ways:

- replace separate ad hoc outputs with one typed representation across PDF, DOCX, images, and other supported formats;
- recover text from scanned PDFs and image-only regions through OCR;
- preserve page layout and reading order instead of relying only on raw PDF text order;
- reconstruct table structure so rows, columns, headers, captions, and cells remain searchable as a table;
- identify and crop pictures, charts, and diagrams while retaining their page coordinates and surrounding context;
- export structured JSON for Silver storage without flattening element types, and create hierarchy-aware chunks for Gold indexing;
- retain provenance so a retrieved paragraph, table cell, or figure description can lead back to the exact page region.

##### Why the earlier native converters were not enough

The accurate explanation is not "Python cannot read PDFs or Word files." Both libraries are useful. The limitation is that extracting strings is not the same as reconstructing a document's meaning and structure. For operational RAG, an instruction, table value, warning, and source location need to stay connected.

The native adapter is in [document_processor.py](../../backend/app/services/evidence/document_processor.py). Its PDF path, shortened from `EvidenceDocumentProcessor._process_pdf`, does this:

```python
reader = PdfReader(path)
for page_number, page in enumerate(reader.pages, start=1):
    text = str(page.extract_text() or "").strip()
    if not text:
        continue
    page_texts.append(text)
    chunks.extend(self._conservative_chunks(text, filename, self._metadata(
        filename,
        page_numbers=[page_number],
        provenance=[{"page": page_number}],
    )))
```

Read that as: "Ask each page for its text, skip empty results, and split the extracted text into retrieval chunks." It preserves page-level provenance, but this path does not run OCR, classify page regions, reconstruct PDF table cells, or retain their bounding boxes.

That creates two different failure types:

- **Missing evidence:** a scanned page is an image, so a text-only operation cannot recover its words. In a mixed document, a page with no extracted text is skipped while other pages still produce output. An ingestion can therefore have useful text and still miss an important scanned procedure.
- **Damaged evidence:** text is returned, but the surrounding structure is lost. On a complex page, the relationship between a heading, its paragraphs, a warning, or table columns may be unclear. This is a risk to evaluate on real documents, not proof that every PDF is extracted incorrectly.

PDFs often encode positioned visual content rather than a semantic document tree. `pypdf` distinguishes text extraction from OCR and explains why tables and document structure are difficult to recover. [pypdf extraction documentation](https://pypdf.readthedocs.io/en/stable/user/extract-text.html)

The DOCX adapter is more structure-aware: `_document_blocks` walks paragraphs and tables in body order, `_heading_level` recognizes Word heading styles, and `_docx_sections` groups content under those headings. It is not simply throwing away every heading or table. However, its table conversion reduces rows to strings:

```python
rows = [" | ".join(" ".join(cell.text.split()) for cell in row.cells).strip()
        for row in block.rows]
current["parts"].append(f"Table {table_number}:\n" + "\n".join(rows))
```

That representation is convenient for embedding, but does not retain a typed table object with explicit cell spans, row/column relationships, or layout coordinates. The adapter also does not interpret text inside screenshots or architecture diagrams.

Finally, `_conservative_chunks` normalizes whitespace and uses `token_target * 3` as a character budget with overlap. This is a deliberately lightweight estimate, not tokenizer-based, hierarchy-aware document chunking. Even when extraction works, a procedure or table can be cut at an inconvenient boundary.

Consider an illustrative runbook table:

| System | Timeout | Required action |
| --- | --- | --- |
| PAYMENT-API | 30 seconds | Check the connection pool before rollback |
| CHECKOUT-SVC | 5 seconds | Check Payment API first |

If retrieval loses which value belongs to which system, the answer can recommend the wrong timeout or action. A good embedding cannot reconstruct a relationship that the extraction pipeline discarded.

The design motivation is therefore: **preserve better evidence before searching it**, rather than trying to fix malformed evidence with a more powerful answer model. These limitations are observable in the adapter's control flow and data shape; they are not invented benchmark results or claims of measured failure rates.

##### What Docling actually is

Docling is a document conversion toolkit, not an embedding model, vector database, or general chat agent. Its converter chooses a backend and processing pipeline for the input format and returns a common document object. [Docling architecture](https://docling-project.github.io/docling/concepts/architecture/)

Think of the difference as:

```text
Text-only extraction:
file -> strings -> character windows

Structure-aware conversion:
file -> ordered document elements -> structured document
     -> source-aware retrieval units
```

The common output, `DoclingDocument`, represents text, tables, pictures, hierarchy, body versus page furniture, and provenance. Layout coordinates are available where the source and conversion support them; do not assume a DOCX has the same stable page geometry as a rendered PDF. [Docling document model](https://docling-project.github.io/docling/concepts/docling_document/)

Docling's standard PDF processing combines specialized stages rather than asking one chat model to perform every task. Layout detection identifies regions, an OCR engine recovers image text when needed, and table-structure recognition reconstructs table relationships. Its model catalog describes these as separate model families. [Docling model catalog](https://docling-project.github.io/docling/usage/model_catalog/)

##### How Docling addresses the extraction problems

| Problem in the native extraction path | Docling capability | Why it matters to this RAG design |
| --- | --- | --- |
| Scanned content has no usable text layer | OCR stage | Recover text before making chunks; record OCR method and warnings |
| Positioned PDF text has weak structural meaning | Layout detection and ordered document representation | Keep a procedure's content in a usable sequence |
| Tables become flattened prose | Table-structure recognition and typed table output | Associate a value with the correct row and column |
| Figures are missing from the searchable representation | Picture elements; optional description enrichment | Keep the original visual and its location, not just derived text |
| Formats produce incompatible extraction shapes | Unified document representation | Normalize PDF and DOCX evidence through one adapter contract |
| Retrieval needs inspectable source references | Element provenance and available layout coordinates | Connect a result to its source region or structure |

This mapping is the architectural reason for selecting Docling, not a guarantee that every document will be interpreted correctly. A table can still have incorrectly merged cells, OCR can misread an identifier, and figure descriptions can contain model errors. The application retains original evidence and an explicitly selectable native
parser for supported formats. Compare conversion paths on a reviewed evaluation
set; an extraction error does not authorize a silent fallback.

Docling does not automatically create the application's entire Bronze/Silver/Gold pipeline. The backend still owns IDs, access scope, database mapping, extraction-run versioning, job lifecycle, embeddings, search projection, and human review. A `DoclingDocument` is an input to that governed process.

##### Option A: call Docling as a Python library

Install the library into the conversion worker's environment:

```powershell
python -m pip install docling
```

OCR and VLM choices can require extra packages or system dependencies. Pin a tested Docling/PyTorch/OCR dependency set in the deployment rather than treating an unpinned installation command as a production build. [Docling installation](https://docling-project.github.io/docling/getting_started/installation/)

The following is an **illustrative adapter**, not an existing repository class. It demonstrates the conversion boundary:

```python
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

class DoclingConversionAdapter:
    def __init__(self, artifacts_path: Path | None = None):
        options = PdfPipelineOptions(artifacts_path=artifacts_path)
        options.do_ocr = True
        options.do_table_structure = True

        self.converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=options),
            }
        )

    def convert(self, source_path: Path) -> dict:
        result = self.converter.convert(source_path)
        if result.status.value != "success":
            raise ValueError(f"Conversion requires review: {result.status.value}")

        document = result.document
        return {
            "structured": document.export_to_dict(),
            "readable": document.export_to_markdown(),
        }
```

The PDF options enable OCR and table processing. DOCX conversion uses the converter's format-specific defaults rather than being sent through PDF OCR. These configuration concepts follow Docling's official conversion examples. [Custom conversion example](https://github.com/docling-project/docling/blob/main/docs/examples/custom_convert.py)

A worker can reuse the adapter instead of loading models for every file:

```python
adapter = DoclingConversionAdapter()
converted = adapter.convert(Path("payment-runbook.pdf"))

silver_payload = converted["structured"]
preview_markdown = converted["readable"]
```

`convert` performs document conversion; `export_to_dict` provides structured output; `export_to_markdown` provides a readable export. Neither export generates the application's embeddings or inserts its database rows. [Docling Python usage](https://docling-project.github.io/docling/usage/)

The adapter above rejects partial conversion for simplicity. A production job can instead retain successful pages, record missing elements, and require review. A successful HTTP response or nonempty Markdown alone is not a completeness check.

Store structured output as extraction evidence, then map elements and locations into Silver records. Use Markdown for preview and searchable text where useful. Keeping only Markdown would lose some of the structure that motivated the conversion layer.

##### How Hugging Face fits: model storage is not remote inference

There are two separate questions:

1. **Where do the model weights come from?**
2. **Where does the model run on the document?**

A model hosted on the Hugging Face Hub can be downloaded and executed in your own worker. That is not the same as uploading the document to Hugging Face for inference. Docling documents automatic first-use downloads and model prefetching for offline execution. [Model prefetching and offline usage](https://docling-project.github.io/docling/usage/advanced_options/)

| Arrangement | What happens to the document | What you operate |
| --- | --- | --- |
| Download weights, call the library locally | The file is processed in your worker | Python dependencies, model files, worker capacity |
| Run your own Docling Serve service | The backend sends the file to your internal service | Conversion API, workers, storage, security |
| Use a remote model/inference endpoint | Selected document content is sent to that endpoint | Approved provider contract, adapter, credentials, data policy |

Do not treat "Docling" as a single model ID for an arbitrary Hugging Face inference client. Its standard pipeline contains multiple components. Docling also supports an optional vision-language-model pipeline; examples include GraniteDocling and SmolDocling models distributed through Hugging Face. A VLM can run locally, while remote VLM use requires a compatible serving interface and explicit configuration. [Docling vision models](https://docling-project.github.io/docling/usage/vision_models/)

For a local GraniteDocling VLM experiment, the documented CLI pattern is:

```powershell
python -m pip install "docling[vlm]"
docling --pipeline vlm --vlm-model granite_docling payment-runbook.pdf
```

This is an alternative conversion pipeline, not a requirement for the standard layout/OCR/table pipeline. "Available on Hugging Face" does not imply a ready-made managed endpoint. Choose the pipeline using document-quality, latency, memory, and hardware measurements, not because a VLM sounds more advanced.

To select the Hugging Face-backed GraniteDocling model through the Python library, the same choice can be expressed as:

```python
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import VlmConvertOptions, VlmPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.pipeline.vlm_pipeline import VlmPipeline

vlm_options = VlmPipelineOptions(
    vlm_options=VlmConvertOptions.from_preset("granite_docling")
)
vlm_converter = DocumentConverter(
    format_options={
        InputFormat.PDF: PdfFormatOption(
            pipeline_cls=VlmPipeline,
            pipeline_options=vlm_options,
        )
    }
)
vlm_document = vlm_converter.convert(Path("payment-runbook.pdf")).document
```

This selects a local VLM pipeline; it is not an HTTP request to Hugging Face. Prefetch its additional artifacts and test the complete dependency set before offline deployment. [Official VLM pipeline example](https://github.com/docling-project/docling/blob/main/docs/examples/minimal_vlm_pipeline.py)

##### Option B: prefetch weights and run the library offline

On an approved machine with network access, download the model bundle:

```powershell
docling-tools models download --output-dir ./docling-models
```

The model-download utility supports an output directory; available model selections depend on the pinned release. [Docling CLI reference](https://github.com/docling-project/docling/blob/main/docs/reference/cli.md)

Transfer the bundle and matching dependency/image build through the approved internal process. Point the adapter at the bundle root:

```python
adapter = DoclingConversionAdapter(
    artifacts_path=Path("/opt/docling-models")
)
converted = adapter.convert(Path("/shared/uploads/payment-runbook.pdf"))
```

`/opt/docling-models` is an example container path, not a path assumed to exist in this workspace. `artifacts_path` directs the pipeline to prefetched artifacts. Remote-service opt-in controls sending document data to external services; it does not itself prevent model-weight downloads. [Advanced configuration](https://docling-project.github.io/docling/usage/advanced_options/)

Operationally, "offline" means more than copying one model file. Package the exact layout/table models, OCR assets and languages, tokenizer/processor files for any selected VLM, and Python/system dependencies required by the configuration. Test the final image with egress disabled. Missing assets should cause a visible job error rather than public runtime downloads.

This deployment fits a restricted platform because conversion stays inside the worker boundary. Model artifacts are release assets, not files fetched unpredictably during an incident.

##### Option C: self-host Docling Serve and call its HTTP API

Docling Serve packages conversion behind an API. For a local demonstration:

```powershell
python -m pip install docling-serve
docling-serve run
```

Alternatively, run the official container locally:

```powershell
docker run --rm -p 127.0.0.1:5001:5001 quay.io/docling-project/docling-serve
```

Its official container distribution supports Docker/Podman deployment. Use a tested immutable image reference in production; keep the service private and add approved authentication, TLS, and network controls. The local API documentation is at `http://127.0.0.1:5001/docs`. [Docling Serve project](https://github.com/docling-project/docling-serve)

The hosted-service boundary is:

```text
Evidence ingestion worker
-> authenticated internal HTTP request with file bytes
-> Docling Serve converts on its CPU/GPU workers
-> structured conversion response
-> backend validates and maps Silver evidence
-> Gold preparation, embeddings, and indexing
```

An illustrative synchronous client is:

```python
from pathlib import Path

import httpx

class DoclingServeClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def convert_pdf(self, source_path: Path) -> dict:
        with source_path.open("rb") as uploaded_file:
            response = httpx.post(
                f"{self.base_url}/v1/convert/file",
                files={
                    "files": (
                        source_path.name,
                        uploaded_file,
                        "application/pdf",
                    )
                },
                data={
                    "to_formats": ["json", "md"],
                    "do_ocr": "true",
                    "do_table_structure": "true",
                },
                timeout=120.0,
            )

        response.raise_for_status()
        payload = response.json()
        if payload.get("status") != "success":
            raise ValueError("Document conversion did not complete successfully.")
        return payload["document"]
```

The file endpoint accepts multipart uploads; `files` is the upload field. Check HTTP and conversion status. For large jobs use `POST /v1/convert/file/async`, `GET /v1/status/poll/{task_id}`, and `GET /v1/result/{task_id}`. Check parameters against the pinned service's OpenAPI schema. [Docling Serve API usage](https://github.com/docling-project/docling-serve/blob/main/docs/usage.md)

This small client omits deployment-specific authentication, retry policy, response-schema validation, and tracing. Those belong in the production adapter. Do not blindly retry a timed-out submission and create duplicate work. The application ingestion job ID and Docling task ID differ; persist their mapping.

For mounted prefetched models, set `DOCLING_SERVE_ARTIFACTS_PATH` to the directory visible **inside the service container**. This is the Serve setting, not the Python constructor argument. [Docling Serve configuration](https://github.com/docling-project/docling-serve/blob/main/docs/configuration.md)

Hosting the conversion service is clearer than exposing each layout, OCR, and table model separately. It preserves one conversion contract while isolating heavy dependencies from FastAPI. CPU/GPU sizing, concurrency, and file/page limits still need measurements on representative documents.

##### Choosing the deployment boundary and explaining it in an interview

Use the library when a controlled worker image can carry the models and conversion load is modest. Use an internal service when workers share the capability, the platform team owns model deployment, or independent scaling and resource isolation matter. Neither changes authority: the converter returns evidence; application services own identity, lifecycle, indexing, and review.

A concise interview answer is:

> The native extraction path was lightweight and useful for clean text documents, but lacked OCR and richer layout understanding, flattened table relationships, and used character-based chunks. I selected Docling so extraction produces structured elements and provenance before retrieval preparation. The worker calls it as a library using locally downloaded weights or through an internal Docling Serve API. Hugging Face distributes model artifacts; it does not have to receive documents. The backend maps evidence into Silver, creates source-aware Gold chunks, and keeps the original source available for citation and verification.

Before calling a conversion strategy better, compare both paths on the same reviewed documents. Check scanned-page coverage, reading order, table-cell associations, exact system IDs, procedure completeness, citation precision, latency, peak memory, and partial failures. Docling addresses the extraction gap; evaluation demonstrates whether a particular configuration improves answers.

##### Database shape after Docling conversion

```text
rag_sources                         Bronze source identity
    └── rag_extractions             Docling conversion run
            └── rag_elements        Silver document elements
                    └── rag_chunk_elements   element-to-chunk lineage
                            └── rag_chunks    Gold retrieval records
```

The tables have different responsibilities:

- `rag_sources` stores the stable source ID, original filename, checksum, storage URI, owner, visibility, version, and lifecycle status.
- `rag_extractions` records one Docling conversion run, including the extractor and model versions, configuration, status, page and element counts, warnings, and timestamps. A source can have multiple extraction runs without losing its identity.
- `rag_elements` stores the typed Silver output: headings, paragraphs, list items, tables, figures, captions, code blocks, formulas, headers, and footers.
- `rag_chunks` stores the Gold representations used for retrieval: source-aware chunk text, full-text search vector, embedding, metadata filters, parent-child context, and citations.
- `rag_chunk_elements` is a bridge table linking every Gold chunk to the exact Silver elements used to create it. This supports many-to-many lineage because one chunk may combine several elements, while one element may appear in both a focused child chunk and a larger parent chunk.

Page position and document order are preserved explicitly in `rag_elements`, not only inside an opaque conversion payload. Useful fields include:

```text
source_id          -> original Bronze document
extraction_id      -> Docling conversion that produced the element
element_id         -> stable Silver element identity
element_type       -> paragraph, heading, table, figure, and so on
parent_element_id  -> containing section, list, table, or figure
page_number        -> original one-based source page
reading_order      -> element position in the human reading sequence
section_path       -> document > chapter > section hierarchy
bounding_box       -> element coordinates on the original page
text_content       -> extracted text when the element has text
structured_content -> table cells, list structure, figure metadata, and so on
provenance         -> extraction method, source region, model/version, warnings
```

For example, a `Root Cause` heading may have `reading_order = 11`, followed by its paragraph with `reading_order = 12` and a supporting table with `reading_order = 13`. Their shared `parent_element_id` and `section_path` preserve the hierarchy. When chunking creates a Gold record, `rag_chunk_elements` retains those element IDs in order, while the chunk citation retains the page number and bounding region.

This produces the retrieval behavior:

```text
retrieve a focused Gold child chunk
-> identify its contributing Silver elements
-> cite the exact page and region
-> fetch the parent section or adjacent reading-order window when needed
-> display or open the original Bronze document at that location
```

The conversion adapter validates page ranges, parent references, bounding boxes, and reading-order continuity before committing an extraction. Uncertain reading order and partial page conversion are stored as warnings so downstream processing does not silently treat an unreliable sequence as authoritative.

Docling runtime dependencies and model artifacts are supplied through approved platform-team infrastructure, avoiding public downloads during production processing. The deployment boundary supports either of these approved shapes:

1. an internally hosted, authenticated Docling Serve endpoint reachable only by the backend; or
2. a versioned offline model and dependency bundle installed in the backend/worker environment without public runtime downloads.

The deployment covers model-artifact hosting, private-registry packages, CPU/GPU and memory requirements, conversion timeouts, file-size limits, authentication, malware/untrusted-file handling, audit logging, and persistent model storage. Browser code never calls Docling directly; a backend-owned conversion client submits the file, validates the structured response, and translates it into the application's Silver contract.

Docling remains replaceable and evidence-tested. It can improve extraction, but it is not guaranteed to interpret every complex table, diagram, or reading order correctly. The conversion boundary retains a lightweight native-parser alternative selected
through configuration. Compare that path with Docling on representative documents
using answer-span coverage, table fidelity, reading order, citations, latency and
failure rates. This is an evaluation method, not an implemented automatic
quality-based engine selector.

### Enrichment strategy: create retrieval-ready Gold knowledge

This section describes the extended enrichment design. The implemented path
stores source/profile metadata, sections, chunks, embeddings, parents, reviewed
FAQ/incident/procedure representations and search projections. Generalized
extraction-run schemas, dedicated exact-term indexes, universal semantic
enrichment and automatic complete-document summaries remain design examples.

Enrichment begins only after extraction has produced traceable Silver evidence. It answers a different question: **what additional representations will help the system find and use this evidence safely?** Enrichment must not overwrite the extracted source or turn a model inference into an uncited fact.

#### Silver to Gold example

Silver contains the faithful extracted element:

```json
{
  "elementId": "element-101",
  "text": "Payment API returned 504 errors because the database connection pool was exhausted.",
  "pageNumber": 3,
  "heading": "Root Cause"
}
```

The enrichment pipeline performs derived operations:

```text
Resolve "Payment API" -> systemId: payment-api
Classify paragraph     -> root_cause
Add labels             -> 504, connection-pool
Create chunk           -> heading + paragraph
Create lexical index   -> exact-term search
Generate embedding     -> semantic search
Attach citation        -> page 3, Root Cause
```

Gold stores the resulting retrieval record:

```json
{
  "chunkId": "chunk-789",
  "elementIds": ["element-101"],
  "chunkType": "root_cause",
  "chunkText": "Root Cause: Payment API returned 504 errors because the database connection pool was exhausted.",
  "systemIds": ["payment-api"],
  "labels": ["504", "connection-pool"],
  "pageNumber": 3,
  "searchTsvector": "generated from chunkText and exact metadata",
  "embedding": [0.021, -0.184, 0.337]
}
```

Enrichment does not overwrite or delete the Silver element:

```text
Silver remains unchanged and inspectable.
Gold is derived from Silver and stored separately.
```

It is understandable to describe this as “changing Silver into Gold,” but the more precise description is:

> Enrichment reads Silver evidence and creates Gold retrieval records from it while preserving the original Silver records and lineage.

#### What enrichment adds

The enrichment pipeline can derive:

- normalized and confirmed `systemId` associations;
- document type, environment, incident time, severity, version, authority, freshness, and lifecycle labels;
- source-specific parent and child chunks;
- short document, chapter, table, or incident-section summaries;
- lexical search representations for exact IDs, error codes, exception names, commands, and configuration keys;
- embeddings for semantic similarity and paraphrase matching;
- image or figure descriptions linked to the original crop and page;
- incident facets such as symptoms, impact, root cause, resolution, and affected systems;
- citations and parent-child pointers that let retrieval expand from a focused child chunk to wider context.

Different sources need different enrichment. A runbook should preserve ordered procedures and heading parents. An incident report should expose summary, symptoms, impact, cause, and resolution as separately searchable facets. An FAQ should keep its question paired with its answer. A table should support retrieval through its caption, headers, relevant rows, and surrounding section without losing the original grid. A diagram description should help discovery but remain labelled as model-derived evidence rather than graph truth.

#### Governed enrichment flow

```text
validated Silver elements
-> resolve candidate systems against stable graph IDs
-> propose classifications, labels, summaries, and figure descriptions
-> build source-aware parent and child chunks
-> generate lexical and embedding representations
-> validate dimensions, provenance, access scope, and lifecycle
-> write Gold records and citations
-> run retrieval and grounding evaluation
-> activate, warn, quarantine, or retry
```

Deterministic transformations should be preferred when possible. Heading paths, page numbers, table coordinates, checksums, and exact identifiers should come from backend code. Models are useful for bounded tasks such as classification, summarization, candidate system detection, or figure description, but their outputs should retain the model/version, source IDs, supporting Silver element IDs, and review status. A generated summary must never become more authoritative than the evidence from which it was derived.

#### Asynchronous and bounded processing

Enrichment should run as durable background work because a large document may produce hundreds of chunks, tables, and figures. The API should return a job ID while a worker advances through explicit stages such as classification, chunking, captioning, embedding, indexing, and evaluation.

Independent tasks may run concurrently, but concurrency must be bounded globally and per model/provider. A queue or semaphore keeps only a controlled number of OCR, captioning, summarization, and embedding calls active at once. This prevents rate-limit spikes, memory exhaustion, runaway cost, and a single large report starving other jobs.

Each stage should be idempotent and record input identity, configuration/model version, attempted count, succeeded count, skipped count, failure details, and retry state. A failed figure description should not force successful text extraction to run again. Because Bronze and Silver remain intact, the system can re-run only the affected enrichment when a chunking strategy, embedding model, classifier, or captioning model changes.

#### Quality and trust boundary

Gold is optimized for retrieval, not automatically more truthful than Silver. Before a new enrichment strategy becomes the default, evaluate it on representative documents and questions. Useful checks include extraction coverage, table-cell fidelity, figure-caption usefulness, answer-span coverage, retrieval precision/noise, expected-source rank, citation specificity, unsupported-claim rate, latency, and partial-failure behavior.

The final trust rule is simple: every Gold record must identify the Bronze source and the Silver element or location that supports it. If an enrichment cannot provide that lineage, it should not be used as evidence in a generated answer.

### Chunking strategy

#### Why chunk documents

Models and vector indexes work better with bounded units of text. A whole 100-page report is too broad for precise retrieval. A single sentence may be too small to explain context. Chunking chooses the useful unit between those extremes.

#### The central trade-off: coverage versus precision

Small chunks tend to improve precision: a returned passage contains less unrelated text, so citations are focused.

Large chunks tend to improve coverage: a procedure, explanation, or answer span is less likely to be split across a boundary.

Overlap helps preserve meaning near boundaries. If one chunk ends halfway through a sentence or procedure, the next chunk repeats a small amount of text. The cost is duplicate index content and potentially repetitive retrieval results.

The correct chunk size is therefore an evaluation decision, not a universal rule.

#### Source-specific chunking

Different source types need different structures.

| Source type | Good chunking approach | Why |
| --- | --- | --- |
| Runbook or manual | Heading-aware parent sections plus focused child chunks | Retrieve the exact step, then expand to the procedure context |
| FAQ | Keep question and answer together; embed the question separately | User wording often resembles the question more than the answer |
| Incident report | Separate summary, symptoms, impact, root cause, resolution, and affected systems | Each part answers a different investigation question |
| Long architecture document | Document and chapter summaries with detailed child chunks | Supports broad orientation and precise citations |
| Logs and metrics | Store compact time-bounded findings, not raw streams | Keeps retrieval useful and avoids treating telemetry as prose |

#### Adaptive retrieval: use the right amount of context for the question

“Dynamic chunking” is often used loosely. The useful idea is not to randomly re-split a document for every question. It is to store a sensible hierarchy during ingestion, then retrieve different levels of that hierarchy according to the question.

- A broad question such as “What does this service do?” benefits from a document or chapter summary and a larger parent section.
- A precise question such as “Which timeout setting is recommended?” benefits from a small, focused child chunk and a narrow citation.
- A procedure that crosses a boundary benefits from adjacent chunks or a parent-section expansion.

This gives the system both global meaning and local precision without putting an entire document into every prompt. Chunk size and overlap remain tunable evaluation parameters: increase context when answer coverage is poor; reduce it when retrieval becomes noisy.

#### Parent-child chunking and context expansion

The chunking strategy is **hierarchical retrieval**: store a document at more than one useful level of detail, then retrieve the smallest useful piece first and expand only when the answer needs broader context.

This parent-child hierarchy is created within Gold, not by treating Silver as
the parent layer. Silver sections and elements are the traceable inputs from
which both Gold parent chunks and Gold child chunks are built.

```text
document
-> chapter or section parent
-> focused child chunk
-> precise citation
```

Think of the parent as the full section of a runbook, such as “Recovering from Payment API timeouts.” Its children are smaller passages within that section: the symptom, the first diagnostic step, the configuration check, and the rollback procedure. Each child retains a link to its parent, its position in the document, and its source citation.

The retrieval flow is deliberately two-stage:

```text
user asks a specific question
-> retrieve the best-matching child chunk
-> inspect whether that child contains enough evidence
-> if yes: answer with its focused citation
-> if no: retrieve its parent section and/or immediate neighbouring children
-> answer with the precise claim and the necessary surrounding context
```

For example, a search for “Which setting should I check when Payment API times out?” may first find a small child chunk containing the exact connection-pool setting. That is excellent for precision. If the setting has an important warning two paragraphs earlier, or the next recovery step immediately after it, the system expands to the parent procedure or adjacent chunks before answering. The final answer can cite the specific step while still giving the user enough context to use it safely.

This solves the main chunking trade-off:

- **Small child chunks** improve retrieval precision. They contain less unrelated text, embed a clearer idea, and give the user a specific citation.
- **Larger parent sections** preserve meaning. They keep prerequisites, warnings, exceptions, and multi-step procedures together.
- **Selective expansion** controls prompt size and noise. The system brings in more text only when the first result is incomplete, ambiguous, or requires explanation.

It is better than indexing only very large chunks, where a good sentence can be diluted by unrelated content, or only very small chunks, where the model may see an instruction without the conditions that make it safe. In an interview, describe it as: *“Retrieve for precision, then expand for completeness.”*

The design still needs guardrails. Expansion should remain bounded: fetch the direct parent and a small adjacent window, not an entire document by default. The evaluation set should test whether the answer span is found, whether required context is preserved, whether citations remain easy to inspect, and whether expansion improves answer quality enough to justify the extra latency and token cost.

### Embedding strategy

Embeddings convert text into vectors so semantically related ideas can be found even when the words differ.

For example, a question about “connection exhaustion” may retrieve a report that says “database pool saturation.” Keyword search alone may miss that relationship. Vector search can connect them.

Embeddings should be generated by backend-owned services, not by a browser or a database trigger. The backend can then record:

- embedding provider and model;
- vector dimensions;
- embedding time and purpose;
- failure and retry information;
- source and chunk identity.

This makes later model changes manageable. If the embedding model changes, the system can re-embed the source corpus in a controlled job rather than leaving an unexplained mixture of vectors.

Embedding text should be meaningful and compact. For an incident record, it can include the summary, symptoms, affected systems, cause status, and resolution notes. For a raw log stream, it should use a backend-generated finding instead of embedding thousands of repetitive lines.

In the Postgres/pgvector storage branch, the configured embedding model must return exactly the configured dimension—2560 in the active schema. Postgres stores it as `halfvec(2560)`, which reduces storage compared with full-precision vectors and permits the configured HNSW index. The model name and provider are stored with each chunk so a re-embedding migration can identify incompatible vectors instead of silently mixing them.

### Indexing strategy

An index is a purpose-built lookup structure that helps the system find relevant evidence without reading every document from beginning to end. In the same way that a book can have a table of contents, a keyword index, and page numbers, a RAG system keeps several representations of the same evidence because users ask different kinds of questions.

Operational questions usually mix two forms of intent:

- **Exact language:** “What does `ERR_CONNECTION_RESET` mean on `PAYMENT-API`?” The system must preserve the literal identifier. A semantically similar phrase is not necessarily correct.
- **Meaning-based language:** “Why are checkout requests failing after the database becomes saturated?” The source may describe the same issue as “connection-pool exhaustion” and share none of the user’s exact wording.

One index is rarely best at both jobs. The retrieval layer therefore keeps complementary indexes over the same Gold-level chunks, along with the metadata that says where each chunk came from and when it is valid. The indexes produce candidates; they do not replace source citations or decide the final answer on their own.

```text
one source chunk
-> lexical representation for exact words and identifiers
-> vector representation for semantic similarity
-> metadata fields for scope, freshness, access, and source type
-> filtered and combined candidates for the final retrieval step
```

#### Lexical index

The lexical index is the “find these words or identifiers” view of the corpus. It should not be described as another copy of the chunk table sorted differently. An index is a separate lookup structure that points to matching rows or search documents. The lexical-search design has three related but distinct parts:

1. **Search representation:** normalized searchable content derived from the chunk text, headings, visible table or figure labels, and selected identifiers.
2. **Access index:** a structure such as a Postgres GIN index or an OpenSearch inverted index that locates matching candidates without scanning every chunk.
3. **Ranking method:** a function such as Postgres `ts_rank_cd` in the Postgres path or BM25 in the OpenSearch evidence projection that orders those candidates by relevance.

In the Postgres path, each Gold chunk has a generated `tsvector`. PostgreSQL tokenizes and normalizes the chosen text, and a **GIN (Generalized Inverted Index)** maps tokens back to the chunks that contain them. GIN is effective for containment-style questions such as “which chunks contain these terms?” It accelerates candidate lookup; it is not itself the relevance-scoring algorithm. A query is converted into a `tsquery`, matching rows are found through the GIN index, and the matching candidates can be ranked with `ts_rank_cd`.

The OpenSearch evidence projection uses an inverted text index with **BM25 (Best Matching 25)** ranking. BM25 gives a chunk more credit when it contains distinctive query terms, gives less additional credit for excessive repetition, and compensates for chunk length. This usually gives stronger corpus-aware lexical ordering than a simple term-match score as the evidence collection grows.

```text
Gold chunk text and selected searchable fields
-> tokenize and normalize terms
-> inverted lookup structure finds matching candidates
-> BM25 or Postgres full-text ranking orders those candidates
-> citation still points to the original Silver element and Bronze source
```

The OpenSearch index is a rebuildable Gold projection, not the authority for the source or its lifecycle. Postgres retains source identity, lineage, access and lifecycle state. If OpenSearch is unavailable, Postgres full-text search remains a practical retrieval path over the same logical Gold chunks.

##### Exact operational terms

Ordinary language analysis can split, stem, lowercase, or discard characters in ways that are undesirable for identifiers such as `PAYMENT-API`, `ERR_CONNECTION_RESET`, `INC-1042`, Kubernetes resource names, commands, and configuration keys. The Gold design therefore keeps a separate normalized `exact_terms` field in addition to analyzed prose.

During enrichment, the pipeline extracts approved identifier types, preserves the displayed value for citation, and stores a canonical comparison form. In Postgres, `exact_terms` can be a text array protected by a GIN array index. In OpenSearch, it is mapped as a non-analyzed `keyword` field. Query processing extracts the same identifier forms from the question and retrieves or boosts exact matches deterministically.

```text
Question: "Did PAYMENT-API report ERR_CONNECTION_RESET in prod?"

exact terms -> payment-api, err_connection_reset
prose terms -> report, connection reset
filters     -> environment = prod
```

Exact matching should be a separate high-confidence signal rather than something left entirely to BM25 or embeddings. BM25 remains valuable for the surrounding language, while the exact-term channel protects operational precision.

Lexical retrieval is strongest when the user knows the exact thing they are looking for, such as:

- system IDs;
- incident IDs;
- exception names;
- error codes;
- configuration keys;
- Kubernetes object names;
- command names.

For example, a query containing `ERR_CONNECTION_RESET` should strongly favour chunks that contain that exact error. A vector search may find text about a similar network failure, but it cannot guarantee that the exact error code was present. Lexical search also makes results easier to explain: “this passage was retrieved because it contains the named system ID and error.”

Its limitation is vocabulary mismatch. A user may ask about “requests getting stuck,” while the source calls the same issue “queue backlog.” Because the literal words differ, lexical search can miss a relevant passage. That is the gap the vector index fills.

#### Vector index

The vector index is the “find similar meaning” view of the corpus. During ingestion, an embedding model converts each chunk into a vector: a list of numbers representing aspects of the chunk’s meaning. At query time, the system embeds the user’s question in the same way and finds vectors that are close to it in this meaning space.

This helps when the source and the user describe the same idea with different words. For example, a question about “connection exhaustion” can retrieve evidence that says “database pool saturation”; “checkout is slow” can retrieve a report about elevated payment latency. It is particularly useful for symptoms, paraphrases, conceptual questions, and historically similar patterns.

The embedding and the vector index perform different jobs:

- the **embedding model** creates the numeric representation;
- **cosine similarity** measures how closely the directions of two vectors align;
- **HNSW (Hierarchical Navigable Small World)** is the approximate-nearest-neighbour index that finds likely nearby vectors efficiently.

HNSW builds a multi-layer graph of vector neighbours. A query begins in the sparse upper layers to move quickly toward the right area, then searches denser lower layers for close candidates. It avoids comparing the query with every stored vector, which makes semantic retrieval practical as the corpus grows. HNSW does not create embeddings and it is not an alternative to cosine similarity: HNSW is the search structure, while cosine is the distance or similarity rule used within that search.

The index has deliberate quality, memory, build-time, and latency trade-offs. More graph connections and broader search improve recall but require more memory and work. The project should choose HNSW construction and query settings through retrieval evaluation rather than copying arbitrary defaults. It should also record the embedding provider, model, dimensions, purpose, and version on every vector-bearing record. Vectors from incompatible models or dimensions must not be silently mixed.

The Postgres storage branch stores embeddings with `pgvector` and creates an HNSW index using cosine-distance operator semantics. The OpenSearch Gold projection holds the corresponding vector field for unified hybrid evidence retrieval. These are rebuildable search representations: the source text, Silver extraction, model identity, and citation remain sufficient to regenerate them.

Vector similarity is not the same as truth or exact matching. It can return a passage that is topically plausible but operationally wrong for the relevant system, environment, version, or error code. For that reason, the system constrains the search with mandatory scope and access filters, keeps exact identifiers as a separate signal, and lets a reranker and verifier inspect the final evidence. A vector hit is a candidate to examine, not proof to state in an answer.

An interview-friendly summary is: *“Embeddings turn meaning into a searchable numeric representation. They solve the wording-mismatch problem, while lexical search protects exact operational language.”*

#### Metadata filters

Metadata filters are the “search only the correct and permitted shelf” part of retrieval. They are structured constraints, not vague relevance hints. Mandatory access fields are applied before evidence can become a candidate; relevance filters are applied as early as the search backend permits.

The searchable Gold contract includes fields such as:

- tenant or scope and visibility policy;
- normalized `systemIds` and graph-derived search scope;
- source type, document type and authority;
- environment, region and cluster when applicable;
- incident ID, severity and operational status;
- source version, effective date, supersession state and lifecycle status;
- event time or evidence time range;
- owner, labels and source-specific tags.

Fields used frequently for equality, range or ordering should be promoted from opaque JSON into typed columns or explicitly mapped OpenSearch fields. In Postgres, B-tree or composite indexes support fields such as scope, lifecycle, environment, version and time; GIN indexes support multi-valued fields such as `system_ids`, `tags` and `exact_terms`. In OpenSearch, identifiers and categories use `keyword` mappings, time fields use `date` mappings, numeric fields use their native numeric types, and analyzed prose remains separate from filter fields.

Filtering and ranking must remain conceptually separate. A document from another tenant is rejected by authorization, not merely ranked lower. A superseded runbook is normally excluded or explicitly requested, while freshness and authority can also become ranking signals among otherwise valid candidates. If a vector backend cannot apply a selective filter efficiently during approximate search, the retriever should over-fetch safely, apply the filter, and continue until it has enough valid candidates rather than returning an under-filled or unauthorized result set.

Filtering first matters for both quality and security. A highly similar chunk from the wrong environment, an expired runbook, or an inaccessible workspace should not become an answer candidate. In an interview, the concise explanation is: *“Lexical search finds the exact term, vector search finds the same idea expressed differently, and metadata makes sure we search only the correct, current, and permitted evidence.”*

#### How the indexes work together

The Gold retrieval layout can be summarized as follows:

| Need | Stored representation | Access/index strategy | Retrieval role |
| --- | --- | --- | --- |
| Exact identifiers | Normalized `exact_terms` plus original display values | Postgres GIN array index or OpenSearch `keyword` field | Deterministic exact retrieval and strong boosts |
| Words and phrases | Weighted searchable text or mapped text fields | Postgres `tsvector` with GIN; OpenSearch inverted index | Lexical candidate generation |
| Corpus-aware lexical relevance | Term statistics and document-length information | OpenSearch BM25 | Order lexical candidates by distinctive query evidence |
| Similar meaning | Versioned embedding vector | `pgvector` HNSW with cosine distance or OpenSearch vector index | Semantic candidate generation |
| Scope and validity | Typed metadata fields | B-tree/composite/GIN indexes or OpenSearch keyword/date/numeric mappings | Authorization, lifecycle and relevance filtering |
| Traceability | Source, extraction, element, page, heading and bounding-box references | Relational keys and stored source pointers | Cite and inspect the underlying evidence |

GIN, HNSW and BM25 are therefore not competing choices. GIN accelerates token or array membership lookups in Postgres, HNSW accelerates approximate vector-neighbour search, and BM25 ranks lexical matches in the OpenSearch path. They solve different parts of the retrieval problem.

### Hybrid retrieval strategy

The actual OpenSearch path has two candidate channels, BM25 and vectors, with
RRF and authoritative Postgres checks. Dedicated exact-term retrieval, generic
authority/version/freshness boosts and cross-encoder reranking in the complete
design below are extensions. The Postgres SQL excerpt is fallback-specific.

The hybrid retrieval service supports OpenSearch evidence search and the Postgres retrieval fallback behind one typed contract. The current OpenSearch path combines BM25 lexical and vector candidates with reciprocal rank fusion, then applies authoritative Postgres validation and content checks. Parent/neighbor
expansion is a separate approved tool call, not an automatic search stage. The
Postgres path defaults to weighted scoring and optionally uses RRF. Exact boosts
and a bounded HTTP reranker are implemented, default-off experiments; a particular
cross-encoder model and its benefit still require qualification.

Postgres fallback flow:

```text
validate query, source UUID, filters, and result limit
-> embed the query through the backend embedding client
-> pre-filter by scope, active source, system IDs, document type/status/date
-> retrieve vector candidates with halfvec cosine distance
-> retrieve lexical candidates with tsvector/websearch_to_tsquery
-> union the candidate IDs
-> normalize semantic and lexical scores
-> hybridScore = 0.6 * semantic + 0.4 * lexical
-> remove weak or structural-only chunks
-> return bounded cited results
```

The key SQL in `backend/app/repositories/evidence_repository.py` uses two common table expressions over the same authorized scope:

```sql
semantic AS (
  SELECT id, 1 - (embedding <=> %(embedding)s::halfvec) AS semantic_score
  FROM scoped
  WHERE embedding IS NOT NULL
  ORDER BY embedding <=> %(embedding)s::halfvec
  LIMIT %(candidate_limit)s
),
lexical AS (
  SELECT id,
         ts_rank_cd(search_vector,
                    websearch_to_tsquery('english', %(query)s)) AS lexical_score
  FROM scoped
  WHERE search_vector @@ websearch_to_tsquery('english', %(query)s)
  ORDER BY lexical_score DESC
  LIMIT %(candidate_limit)s
)
```

This is a good interview example because it shows that hybrid retrieval is not a vague prompt technique. It is a deterministic backend operation: create two candidate sets, preserve filters and access scope, normalize incomparable score ranges, combine them with an explicit weighting policy, and retain citations.

Full evidence retrieval flow:

The retrieval process is intentionally staged.

```text
question + session context
-> derive a bounded retrieval intent
-> resolve related systems where needed
-> apply scope and metadata filters
-> retrieve exact-term candidates
-> retrieve BM25 lexical candidates
-> retrieve HNSW vector candidates using cosine distance
-> combine rankings with reciprocal-rank fusion
-> apply explicit authority, version and freshness rules
-> cross-encoder rerank a bounded candidate set when useful
-> decide whether context is sufficient
-> fetch parent or adjacent context if needed
-> generate answer with citations
```

#### Why hybrid search

Keyword retrieval and semantic retrieval fail differently.

- Keyword retrieval is excellent for `ERR_CONNECTION_RESET` or `PAYMENT-API`, but weak when the user uses different wording.
- Vector retrieval understands broader meaning, but can return a plausible yet irrelevant semantic match.

Hybrid retrieval combines them without pretending their raw scores are directly comparable. The retriever independently obtains exact-term, BM25 lexical and vector candidate lists after applying the required filters. **Reciprocal-rank fusion (RRF)** then combines their positions rather than their raw scores:

```text
RRF(document) = sum(1 / (k + rank_in_result_list))
```

Here, `k` is a smoothing constant, commonly around `60`, and each retrieval list in which the document appears contributes to its fused score. For example, a chunk ranked first by lexical search and third by vector search receives `1 / (60 + 1) + 1 / (60 + 3)`. This rewards evidence that ranks highly through more than one retrieval route without requiring a BM25 score and a cosine-similarity score to share the same numeric scale. A strong result from only one route can still rank well, while agreement between routes gives a result an additional boost.

Deterministic boosts can then favour exact identifier matches, authoritative sources, applicable versions and fresh evidence, provided every boost is visible in retrieval diagnostics. A **cross-encoder reranker** receives the complete question and each of only the best fused candidates together, scores their relevance more carefully than independent embeddings can, and returns a smaller final set. Because cross-encoding is more expensive, it reranks tens of candidates rather than searching the entire corpus. If no reranker is used, the RRF score determines the final retrieval order; when a reranker is used, RRF is the candidate-fusion score and the reranker determines the final ordering.

```text
authorized and metadata-filtered search space
-> exact-term candidates
-> BM25 lexical candidates
-> HNSW semantic candidates
-> reciprocal-rank fusion
-> explicit authority, version and freshness rules
-> cross-encoder reranking of a bounded candidate set
-> parent or adjacent context expansion
-> cited evidence for generation
```

The exact fusion constants, candidate counts, HNSW search breadth, boosts and reranker threshold are evaluation parameters rather than permanent truths. They should be selected using representative questions and measured with retrieval hit rate, identifier accuracy, citation usefulness, latency and answer-grounding results.

#### Conversation-aware retrieval and sufficiency checking

Users often ask follow-up questions such as “What about the one before that?”
The current helper prepares bounded context for explicitly signaled follow-ups;
the agent can then choose a more precise standalone query. The original question
remains authoritative. This implements a conservative subset of the general
conversation-rewriting design, not arbitrary reference resolution.

```text
recent conversation + current question
-> resolve references and rewrite only the retrieval intent
-> search with the standalone query
-> retain original question, rewritten query, and chosen scope in the trace
```

After retrieval, the system asks a narrow question: *Do these results contain enough evidence to answer this request?* If not, it can expand deliberately: retrieve a parent section, adjacent chunks, another permitted source type, or ask the user for the missing scope. This is more reliable than silently generating from incomplete top-k results.

### Answer generation, citations, and verification

The retrieval system should not stop at “top five chunks.” It must decide what can safely be said from them.

The answer workflow should:

1. distinguish graph facts, current telemetry, document evidence, and historical memory;
2. attach citations to factual document claims;
3. label hypotheses and gaps clearly;
4. ask for more evidence or abstain when the retrieved context is insufficient;
5. verify important claims against the supporting chunk, graph result, or signal;
6. avoid turning an old incident into a claim about the current incident.

For higher-stakes operational modes, the grounding policy fails closed: if a factual claim lacks support, remove it or return “insufficient evidence.” Lower-risk modes can preserve an unverified advisory response, but they should label it clearly.

### From evidence to long-term memory

Not every document should become permanent memory. The useful pattern is:

```text
source evidence
-> retrieved or reviewed finding
-> proposed summary, resolution note, or failure pattern
-> validation and grounding checks
-> human approval
-> durable long-term memory
```

Long-term memory should keep its source references, scope, lifecycle status, confidence, and expiration or review rules. The goal is to build institutional learning without allowing raw model summaries to rewrite operational truth.

## The complete operational RAG pipeline

This section is an extended design walkthrough. The implemented document and
memory paths are identified above. General live telemetry, extraction-run
schemas, exact-term channels, broad freshness/version rules, semantic enrichment
and cross-encoder reranking are design extensions, not a company rollout claim.

This section explains the full, production-ready RAG design as one connected system. It combines document and observability evidence, governed ingestion, hybrid retrieval, evaluation, and the architectural lessons adapted from the IPOS Final Sharing into a single workflow for dependency investigations.

```text
Documents, incident reports, runbooks, deployment notes, logs, metrics, and tickets
-> controlled ingestion and source ownership
-> Bronze raw source
-> Silver extracted and normalized evidence
-> Gold retrieval-ready knowledge
-> graph-scoped hybrid retrieval
-> LangGraph evidence gathering
-> grounded answer, citations, and verification
-> reviewed long-term memory
-> continuous evaluation and operational feedback
```

### Step 1: collect trustworthy sources

The pipeline begins with an evidence source, not with a model prompt. Sources can include runbooks, incident reports, deployment notes, ticket exports, architecture documents, uploaded evidence, bounded log findings, and metric summaries.

Every source needs an identity before it becomes searchable. The system records where it came from, who can access it, which systems it relates to, its time range, environment, version, lifecycle status, and whether it is active or superseded. This is important because the most semantically similar document is not necessarily the right one. An old runbook, a production incident from another environment, or an expired policy should not quietly become the basis of an answer.

The user-facing workflow remains reviewable:

```text
submit source
-> validate type and scope
-> preview extracted content
-> confirm relevant systems and category
-> queue ingestion
-> expose progress, errors, and citations
```

This creates traceability from the first interaction. The source is never reduced to an anonymous vector with no owner or origin.

### Step 2: preserve Bronze evidence

Bronze is the raw, immutable starting point. It preserves the original uploaded document or a stable reference to an external source such as a log query, metric query, or ticket export.

Bronze records preserve:

- original content or immutable source reference;
- source ID, checksum, filename, and collection time;
- source owner, scope, access rules, and retention state;
- source URI or query plus the original time window;
- parser and ingestion version when relevant.

Bronze exists so the system can reprocess evidence when extraction improves, audit an answer later, and prove what the original source said. A model summary can change. The raw source must remain available.

### Step 3: create Silver evidence

Silver is the clean, normalized, traceable representation of Bronze. It turns a document or operational result into structured evidence while retaining provenance.

For documents, Silver can preserve extracted text, headings, sections, page numbers, tables, figure references, timestamps, document type, system mentions, environment, version, severity, and author or owner metadata. For incident reports, it can identify the summary, symptoms, impact, root cause, resolution, affected systems, and incident time. For logs and metrics, Silver should contain compact bounded findings and the original query reference instead of copying raw high-volume telemetry into the knowledge store.

Silver is deliberately model-independent. It captures what the source contains before optional AI enrichment. This matters because an enrichment model may be changed, retried, or corrected without losing the original extraction and provenance.

### Step 4: create Gold retrieval knowledge

Gold is the retrieval-ready layer. It transforms Silver evidence into units that can be searched, ranked, cited, and used in answers.

Gold contains:

- focused chunks with precise source locations;
- embeddings for semantic similarity;
- lexical search representations for exact matching;
- summaries, labels, and normalized system associations;
- source version, freshness, authority, and lifecycle fields;
- parent-child context relationships;
- citations back to the original source and the Silver location.

Gold does not replace Bronze or Silver. A returned chunk must still lead back through its transformation history to the original document, report, log query, or metric window. That lineage makes the answer auditable.

### Step 5: extract and enrich without losing trust

The extraction strategy begins with the simplest reliable technique for the source. Text-first PDFs and DOCX documents can provide paragraphs, headings, tables, and pages. When the evidence corpus contains scanned reports, complex visual tables, screenshots, or architecture diagrams, the pipeline adds OCR, layout analysis, and figure/table understanding.

Figure enrichment follows a controlled pattern:

```text
figure or table
-> retain page and surrounding section context
-> generate a structured caption or explanation
-> attach the caption to the original figure reference
-> make it searchable without losing provenance
```

The goal is not to ask a model to invent a description. The goal is to make visual operational information retrievable while retaining the page, figure, and source that support it.

Extraction and enrichment run as durable background jobs. Large reports may contain hundreds of chunks or many figures. A queue and bounded concurrency keep processing predictable: work can happen in parallel, but the system caps simultaneous model and embedding calls to avoid rate limits, runaway cost, or opaque failures. Each task records its status, count, errors, and retry path.

### Step 6: use source-aware chunking

Chunking determines the unit that retrieval returns. The goal is to return enough context to answer a question, while keeping the citation focused enough for a human to inspect.

#### Coverage and precision

Chunking has a real trade-off:

- Short chunks usually give precise, low-noise citations.
- Long chunks preserve broader context and reduce the chance that an answer is split across a boundary.
- Overlap repeats a small amount of neighboring text so a procedure or answer that crosses a boundary remains retrievable.

There is no universal ideal chunk size. The system measures the trade-off on real questions. It compares whether the expected answer is fully represented in a chunk, how much unrelated text surrounds it, whether the right source appears near the top, and whether users can follow the citation.

#### Chunk by document meaning, not only by token count

The pipeline uses different chunking strategies for different sources.

| Source | Chunking strategy | Retrieval benefit |
| --- | --- | --- |
| Runbook or manual | Heading-aware parent sections with focused child chunks | Finds the exact instruction and can expand to the complete procedure |
| FAQ | Keep each question and answer paired; embed the question too | Matches how users ask questions while preserving the answer |
| Incident report | Separate summary, symptoms, impact, root cause, resolution, and affected systems | Lets the agent retrieve the exact incident aspect needed |
| Architecture document | Document and chapter summaries plus detailed child chunks | Supports broad orientation and precise technical citations |
| Logs and metrics | Compact time-bounded findings with representative evidence | Avoids treating raw streams as prose while preserving current signal context |

#### Parent-child context expansion

The strongest design uses hierarchical chunks:

```text
source document
-> chapter or section parent
-> focused child chunk
-> exact citation
```

The retriever first finds the small child chunk because it is precise. If the answer requires more context, it retrieves the parent section or neighboring chunks. This is better than making every chunk large, which would reduce citation quality and introduce unnecessary noise.

### Step 7: generate embeddings and indexes

An embedding turns a piece of text into a vector that represents meaning. This lets the system connect related language even when exact words differ. A query about “connection exhaustion” can retrieve evidence that uses the phrase “database pool saturation.”

Embedding generation stays in backend services so the application can validate vector dimensions, record the model and provider, batch work, retry failures, and re-embed the corpus deliberately when the model changes.

The pipeline stores more than embeddings:

| Retrieval representation | Best at finding |
| --- | --- |
| Exact-term index | Canonical system IDs, exception names, error codes, ticket IDs, configuration keys, commands, and Kubernetes object names without analyzer ambiguity |
| Full-text or lexical index | Words, phrases, headings and surrounding operational language, ranked through Postgres full-text search or OpenSearch BM25 |
| Vector index | Similar concepts, paraphrases, symptoms, and historical patterns found through HNSW approximate search using cosine distance |
| Metadata indexes and filters | Correct scope, system, environment, time range, source type, version, lifecycle, visibility, freshness and authority |
| Lineage keys and source pointers | The Silver elements, page or region, extraction run and Bronze source needed for an inspectable citation |

The system indexes the source and its chunks with their relationship to the graph. This means a question can search “timeout” within the systems related to Payment API rather than across every document in the organisation.

### Step 8: retrieve evidence with graph-scoped hybrid search

Retrieval is a controlled decision process, not a single vector lookup.

```text
question and session context
-> rewrite conversational references into a standalone retrieval intent
-> resolve systems and graph scope where relevant
-> apply access, lifecycle, version, environment, and time filters
-> retrieve exact operational identifiers
-> retrieve BM25 lexical candidates
-> retrieve HNSW semantic candidates using cosine distance
-> combine independent rankings with reciprocal-rank fusion
-> apply explicit exact-term, authority, version, and freshness rules
-> rerank a bounded candidate set with a cross-encoder when useful
-> check whether the evidence is sufficient
-> expand parent or adjacent context when needed
```

#### Why graph scope comes first

Dependency questions often contain vague words such as “timeout,” “slow,” or “failure.” Searching a whole corpus for those terms creates noise. The graph provides the structural scope: the system itself, nearby dependencies, possible upstream causes, and possible downstream impact.

That scope improves both retrieval quality and cost. It reduces irrelevant candidates before vector search or document expansion. It also creates a better answer because the agent can distinguish a document about a similar symptom in an unrelated service from evidence about the relevant dependency neighborhood.

#### Why hybrid retrieval is stronger than one method

Lexical search, commonly implemented with **BM25**, is excellent when a user names `PAYMENT-API`, an exact error code, or an incident ID. BM25 scores documents by the distinctive query terms they contain while avoiding a simple bias toward very long documents. Vector search is excellent when the user describes a symptom in different words from the document. Neither is enough alone.

Hybrid retrieval obtains candidates from exact-term, BM25 and vector channels, filters them by metadata, and combines their rankings with reciprocal-rank fusion. Fusion is useful because BM25 and cosine scores are not naturally on the same scale: it combines result positions rather than assuming that one raw score is directly comparable to the other. A cross-encoder can then compare the complete question against each item in a small fused candidate set more carefully. The system uses it only when evaluation shows that it improves accuracy enough to justify its latency and cost.

#### Rewrite, retrieve, inspect, expand

For multi-turn conversations, the pipeline first resolves references such as “that service,” “the previous incident,” or “the one before it” into a standalone retrieval query. It records both the original question and the rewritten search intent so the process remains inspectable.

The implemented agent can validate a structured sufficiency assessment and
schedule up to two missing-source lookups. Their order is model-proposed and
backend-guarded; a fixed parent-first strategy would be a separate policy. The
writer receives remaining gaps instead of permission to fill them with speculation. This is the retrieval equivalent of an agent loop: obtain evidence, assess whether it is enough, and take the smallest justified next action.

### Step 9: let the agent gather evidence, not guess

The LangGraph workflow uses the RAG pipeline through approved tools. It does not simply dump every retrieved chunk into a prompt.

For a dependency investigation, the agent may:

1. resolve a user reference to a stable system ID;
2. use graph tools to establish current impact or root-cause candidates;
3. retrieve relevant evidence chunks using the graph scope and metadata filters;
4. recall reviewed historical memories only when they add useful context;
5. request parent context when the retrieved child is not enough;
6. build an evidence brief that keeps graph facts, current signals, documents, and historical lessons distinct.

The agent chooses the smallest sufficient set of tools. It does not fan out across every source on every request. Bounded parallel source gathering with limits per investigation, session,
backend and model provider is an extended design; the current registered tool
loop executes one selected tool action at a time.

### Step 10: compose a grounded answer

The reasoning model receives a bounded evidence packet. Its job is to answer in a way an operator can use:

- state graph-derived current impact separately from document evidence;
- explain what the relevant runbook, incident report, or deployment note says;
- identify useful prior patterns as historical context;
- state the confidence and evidence gaps;
- recommend the next approved check where evidence is incomplete;
- attach citations that lead the operator to a source, page, section, chunk, or time window.

The verifier then checks that factual claims map back to the evidence packet. It can reject unsupported claims, request one more bounded retrieval step, soften an uncertain conclusion, or require an “insufficient evidence” answer.

This prevents a common RAG failure: retrieving a relevant passage, then allowing the model to add plausible but uncited details around it.

### Step 11: promote durable learning carefully

An investigation can produce a valuable reusable lesson. For example, a confirmed incident may show that a database connection-pool setting caused a specific timeout pattern after deployment.

The system promotes that lesson through a governed path:

```text
cited evidence and investigation result
-> draft failure pattern, resolution note, or investigation summary
-> validate system association, source references, and confidence
-> run grounding checks
-> human review and approval
-> active long-term memory
```

Long-term memory makes future investigations faster, but it remains historical context. It never overrides a current graph result or a current telemetry signal.

#### Keep temporary context and durable knowledge separate

A mature knowledge design separates three lifetimes:

| Knowledge layer | Purpose | Retention and authority |
| --- | --- | --- |
| Session context | Keeps the current conversation coherent: selected system, recent tool results, and user references | Short-lived convenience state; not evidence by itself |
| Evidence corpus | Stores source-backed documents and retrieval-ready chunks | Searchable while the source is valid; every result must cite its origin |
| Reviewed long-term memory | Stores reusable lessons, patterns, and resolutions | Durable but governed historical knowledge; points back to evidence and never proves live state |

This separation prevents a common failure mode: treating a transient chat message or an unreviewed model summary as institutional truth.

### Step 12: evaluate, monitor, and improve the whole pipeline

A full RAG pipeline must prove that it works. The evaluation set contains real questions, expected source IDs, expected answer spans, graph associations, source constraints, and true no-answer cases.

| Measurement | Why it matters |
| --- | --- |
| Answer-span coverage | Shows whether chunking preserved the evidence required to answer |
| Precision/noise | Shows whether the retrieved context is focused enough to cite |
| Recall@K and reciprocal rank | Shows whether the right source appears early enough |
| Citation usefulness | Shows whether an operator can inspect the claimed evidence |
| Abstention accuracy | Shows whether the system avoids inventing an answer when evidence is missing |
| Unsupported-claim rate | Shows whether generation adds claims beyond retrieved support |
| Answer acceptance rate | Shows whether users found the final answer useful enough to accept or use |
| Manual-correction rate | Reveals where users repeatedly have to repair answer content, scope, or citations |
| Hallucination / grounding-failure rate | Tracks answers that assert claims the available evidence cannot support |
| Latency and cost | Shows whether the design remains usable in incident response |

The evaluation set can be bootstrapped from real questions and carefully reviewed synthetic question-answer pairs generated from trusted sources. Synthetic cases help widen coverage, but representative human-reviewed cases and genuine no-answer cases remain essential; a model should not be graded only against its own invented answers.

The team changes one strategy at a time: chunk size, overlap, embedding model, metadata filters, lexical/vector fusion, reranking, query rewriting, or context expansion. The new strategy is adopted only when it improves the same reviewed evaluation cases without unacceptable cost or latency. Usage feedback and correction patterns then close the loop: they show not only whether a source was retrieved, but whether the answer was actually useful and trustworthy.

### Step 13: use current observability signals responsibly

The complete pipeline also supports ongoing detection and investigation.

```text
metrics, logs, deployment events, and platform signals
-> deterministic threshold and baseline checks
-> normalized abnormal-signal packet
-> graph-scoped evidence and historical retrieval
-> agent ranks hypotheses and suggested checks
-> verifier checks the explanation
-> human reviews incident candidate and proposed learning
```

The system starts with cheap deterministic checks such as rising error rate, latency spikes, restart changes, readiness gaps, timeout counts, and baseline multipliers. It calls RAG and models only after a signal is abnormal. This keeps expensive AI work out of the healthy-system path.

The final output should describe risk and supporting evidence, not promise a future outage. For example: “Checkout is at elevated risk because Payment API timeout counts are rising, Payment API is upstream of Checkout in the graph, and a previous reviewed incident had a similar pattern.” The first two are current evidence. The last is historical context.

### The core RAG philosophy

The complete design follows one rule:

> Preserve the source, transform it traceably, retrieve it precisely, explain it with the right authority, verify the claims, and turn only reviewed lessons into durable memory.

The IPOS Final Sharing shaped the way this pipeline is explained: staged ingestion, controlled enrichment, chunking trade-offs, semantic retrieval, exact source context, bounded asynchronous processing, and evaluation. This project applies those ideas to operational dependency intelligence, where graph scope, historical memory, and current signals must all remain distinguishable.

## Interview-ready explanations and glossary

### Why use RAG instead of only model memory?

> Operational knowledge changes and must be inspectable. RAG retrieves current project documents or reviewed historical evidence at answer time, so the response can cite a runbook, report, or source location. It also makes the knowledge base updateable without retraining a model.

### What is hybrid retrieval?

> Hybrid retrieval combines BM25-style keyword search, which is strong for exact identifiers and error messages, with vector search, which is strong for meaning and paraphrasing. Metadata filters narrow the scope first, rank fusion combines candidates fairly, and a reranker can improve ordering only after evaluation proves that it helps.

### How do you make a multi-turn RAG conversation reliable?

> I first convert ambiguous follow-ups into a standalone retrieval intent using the relevant conversation context, while keeping the original question for traceability. After retrieval, I check whether the evidence is sufficient. If not, I expand to a parent section, adjacent chunks, or another allowed source, or I ask for clarification rather than generating around a gap.

### How do you know whether RAG is improving?

> I evaluate retrieval and answer quality separately. The current document evaluator measures literal Answer Hit, phrase coverage, answer MRR, source/chunk/citation hits, and separate reviewed/optional AI precision. It does not measure true corpus recall or generated-answer quality. Citation entailment, abstention, unsupported-claim rate and application-level answer evaluation are separate follow-up work. I change one variable at a time and keep only improvements that hold on reviewed cases within the latency and cost budget.

### What are Bronze, Silver, and Gold?

> They are staged data-quality layers. Bronze preserves the original source. Silver extracts and normalizes traceable content. Gold creates retrieval-ready records such as chunks, embeddings, labels, and citations. The separation makes reprocessing, auditing, and retrieval quality easier to manage.

### Why do chunks need overlap?

> An answer or procedure can cross the point where one chunk ends. A small overlap repeats nearby context in the next chunk, reducing the chance that retrieval returns only half the evidence. The trade-off is duplicated content, so overlap must be measured rather than chosen arbitrarily.

## Continue reading

See [RAG evaluator](rag-evaluator.md) for the implemented scoring and reporting contract. See [agent design](agent-design.md) for the bounded evidence-gathering loop and the routing, reasoning, and verifier roles. See [reliability and day-2 operations](reliability-and-day-2-operations.md) for job recovery, retries, degradation, observability, and safe releases.

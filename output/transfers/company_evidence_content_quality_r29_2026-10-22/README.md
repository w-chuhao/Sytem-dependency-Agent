# Company evidence R29 — ingestion and retrieval content quality

Prepared October 22, 2026. This is an additive, non-cumulative overlay in the
evidence-first routing/document-profile RAG family. It requires the current
application baseline: evidence R5–R19, R22 (incorporating R20/R21), R23/R24,
AI-agent R1–R6, and Docling R9/R10, or verified equivalent merged source.
Keep evaluator R25–R28 if installed; they are not replaced or included.
Historical R1–R28 evidence and Docling R1–R10 source records and revision
READMEs were reviewed. No earlier production file is included unchanged.

## Changes and exact files

Deploy only the five paths in `FILES_TO_COPY.txt`:

- `backend/app/services/evidence/content_quality.py` (new)
- `backend/app/services/evidence/document_processor.py`
- `backend/app/services/evidence/retrieval.py`
- `backend/app/services/evidence/conversion/normalizer.py`
- `backend/app/services/evidence/conversion/preparation.py`

The shared content policy checks the body after a known heading prefix. Plain
report titles and empty labels no longer fill ordinary answer results; bare
dates/times remain eligible for explicit date/time questions. Short facts and
labelled timeline/table rows remain eligible. Exact duplicate bodies are collapsed
only inside the same source, section, heading and page/slide location. The
highest-ranked citation survives; equal text in different incidents is retained.
Filtering precedes the final limit and uses the existing bounded candidate pool.

New Docling preparations recover conventional incident section titles when
mislabelled as text, group neighboring prose under the same section/page/slide,
retain all contributing element references, and keep table rows separate with
their column labels. Search text receives at most one local heading rather than
the full repeated outer annex path. Raw section text and full heading metadata
remain available. Native and Docling text splitting prefer complete sentences
and align overlap to whole words, within the existing character budget.

Normalizer version 2 participates in the preparation fingerprint. The company
preparation file preserves R9's Python/HTTP converter selection, option hashing,
offline runtime and conversion metadata; it is not the local HTTP-only variant.
Retrieval builds on the R23 OpenSearch/RRF implementation and retains Postgres
scope/lifecycle/filter checks, stable IDs, fallback and backend diagnostics.
The company snapshot's older Postgres retrieval receives the equivalent content
policy separately; it must not replace the packaged R23-based retrieval file.

This overlay adds no model calls, reranker, schema, index mapping, dependency,
provider configuration, chat-routing or memory-lifecycle changes. Existing
embeddings and stored chunks are not rewritten by deploying it.

## Stage, compare, back up, and copy

The ZIP is only transport. Extract it outside the target checkout, or use the
loose folder. Set the actual staging and target paths:

```sh
TRANSFER_DIR=/home/coder/transfer-staging/company_evidence_content_quality_r29_2026-10-22
TARGET_REPO=/home/coder/projects/cs-innovation

python3 "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

If comparison or preflight reports newer/conflicting edits, merge that path
manually and omit it from the copy loop. In particular preserve newer company
converter settings and any retrieval changes beyond the R23 baseline.
For files whose whole-file comparison is safe:

```sh
BACKUP_DIR="$HOME/transfer-backups/evidence-r29-$(date +%Y%m%d-%H%M%S)"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
```

Verify the actual worker service names first. Preserve company Nexus/TLS, private
settings, AI assignments and all named volumes. No migration, index deletion,
database clearing, Docling reinstall or automatic document reprocessing is needed.

## Verify existing retrieval, then new ingestion

First rerun the existing private benchmark against unchanged stored evidence.
This isolates filtering/deduplication from ingestion changes. Use a distinct
report name in the same persistent directory so R28 AI judgments can be reused:

```sh
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=1 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/aps-r29-filter-only.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

Retain any custom case path/scope/model arguments from your earlier run. Inspect
the new timestamp, judged/error counts, answer ranks, precision, and actual text.
Failed AI batches are a separate issue from retrieval quality. This overlay does
not change the evaluator's literal matching or repair private expected answers.

Next prepare a genuinely new representative document in an isolated trial scope
or the existing review flow. Check heading-only/date-only fragments, complete
resolution facts, timestamp/event pairs, table labels, provenance and citations
before confirmation; then confirm indexing and compare document search and chat.
Tables and short facts such as `Owner: Operations` must remain searchable.

Important: uploading identical content reuses the old source. Deploying R29,
renaming a file, or running OpenSearch/parent backfills does not re-chunk that
source. Already prepared artifacts and selected section IDs remain valid; new
section recovery can change IDs only during a new preparation. Reprocessing
existing documents needs a separately reviewed per-source process that renews
chunks/embeddings, updates the search projection and reviews affected labels and
memory citations. This package performs none of those data mutations.

## Verification and limits

See `VERIFICATION.txt` for final offline results, including the reconstructed
R22–R28 company application overlay. Tests remain in the local/company source
trees and are deliberately excluded from the transfer. No private cases,
reports, documents, cache, settings, credentials, weights or JSON members ship.
No live company deployment, benchmark improvement or live Docling quality is
claimed. Candidate exhaustion can still return fewer than K results; there is
no deeper second retrieval or semantic reranking in this increment.

Roll back by restoring the four existing files from the backup and rebuilding /
recreating the shared backend consumers. The new helper is harmless if left
unreferenced. Keep all existing documents, artifacts, reports, caches and volumes.

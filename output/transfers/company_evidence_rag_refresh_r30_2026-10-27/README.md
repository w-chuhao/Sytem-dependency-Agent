# Company RAG refresh command — R30

Prepared October 27, 2026. Additive, non-cumulative evidence-family transfer.
Requires R29 on the company application baseline: evidence R5–R19, R22
(incorporating R20/R21), R23/R24, AI-agent R1–R6 and Docling R9/R10, or verified
equivalent merged code. Evidence R1–R29 and Docling R1–R10 available references
were reviewed. This package incorporates no earlier production files; retain
the R25–R28 evaluator separately. No live deployment is claimed.

## What to copy

The ZIP transports this folder. Extract it into staging **outside** the company
checkout. Deployment copies only these eight paths from `FILES_TO_COPY.txt`:

```text
backend/app/rag_refresh.py
backend/app/repositories/evidence_refresh_repository.py
backend/app/services/evidence/refresh/__init__.py
backend/app/services/evidence/refresh/cli.py
backend/app/services/evidence/refresh/policy.py
backend/app/services/evidence/refresh/preparation.py
backend/app/services/evidence/refresh/projection.py
backend/app/services/evidence/refresh/service.py
```

No tests, settings, model clients, dependencies, migration, Compose file, private
data, certificates or JSON files are included. No transport filenames need renaming.

## One-time installation

Set these paths to your actual staging folder and existing company checkout:

```bash
TRANSFER_DIR=/home/coder/transfer-staging/company_evidence_rag_refresh_r30_2026-10-27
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

All eight paths are new. If preflight or comparison finds a conflicting existing
file, merge it and omit it from the copy loop. Once comparisons are resolved:

```bash
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
```

Use the live service names. These commands load new Python source into the shared
backend image and its consumers. Keep company Nexus/TLS, private settings and
all named volumes. Do not run database-clearing commands for this refresh.

## Routine commands after installation

Preview the default team's active document sources (no writes/model calls):

```bash
docker compose exec -T backend python -m app.rag_refresh --dry-run
```

Refresh those sources:

```bash
docker compose exec -T backend python -m app.rag_refresh --apply
```

These commands do not restart or recreate containers. Wait for current ingestion
and memory-promotion work to finish before applying; avoid starting new imports
or promotions during the run. Read-only chat can continue, but its search results
can temporarily be incomplete while a source's search projection is reconciled.

Use a source UUID printed by dry-run to limit a trial:

```bash
docker compose exec -T backend python -m app.rag_refresh --source-id SOURCE_UUID --dry-run
docker compose exec -T backend python -m app.rag_refresh --source-id SOURCE_UUID --apply
```

Add `--scope-id YOUR_SCOPE` to either command if your documents use another scope.
Mixed-document parents are review containers; active child UUIDs are printed and
refreshed individually. Selecting a parent UUID fails clearly rather than expanding
into unreviewed children. Structured event/metric uploads are outside this command.

Repair/repopulate the document search index from existing Postgres chunks only:

```bash
docker compose exec -T backend python -m app.rag_refresh --reindex --dry-run
docker compose exec -T backend python -m app.rag_refresh --reindex --apply
```

This also recreates a missing configured document index. It does not refresh
chunking or embeddings and does not touch the active-memory index. For memory
projection repair use the existing R23/R24 memory backfill runbook.

## How refresh works

- The first automatic run establishes version tracking for each active source,
  prepares it with the installed R29 processor and embeds it. Subsequent identical
  runs skip completed sources; normal ingestion does not yet write R30 checkpoints,
  so even a recently ingested source gets this initial refresh once.
- Fingerprints cover extraction code/options, normalization/chunking/hierarchy
  code and chunk budgets, plus embedding model/endpoint/dimensions. Retrieval
  filtering, prompts and evaluator changes do not invalidate these fingerprints.
  A model replacement behind an unchanged endpoint/model name is not detectable.
- Extraction changes reuse the original upload. Chunking changes reuse R30's
  saved raw Docling output when available. Older `.conversion.json` files contain
  normalized output, not the original Docling structure: the first refresh may
  call Docling again on the saved file. Keep the configured converter available;
  no reinstall or manual re-upload is needed.
- Conversion caches and successful per-text embeddings survive interruptions in
  the upload volume under `.rag-refresh/`. Mixed children share raw conversion
  caches. Source-specific private pre-change snapshots preserve source metadata,
  old chunks/vectors and parent passages for inspection. These files consume disk
  space, are not exported, and are not an automatic restore command.
- New chunks/vectors are prepared before a single Postgres transaction switches
  one source. Source IDs, categories, confirmed system associations, other sources,
  Neo4j, sessions and memory contents are preserved. Byte-identical text with
  matching location retains its chunk ID and citation label. Changed chunks get
  new IDs; private evaluation chunk labels must be reviewed afterwards.
- Existing reviewed conversion artifacts remain intact for the current section
  review/memory-draft UI. R30 refreshes searchable chunks; it does not regenerate
  AI memory drafts or replace the original review artifact. Mixed selections use
  original element provenance/content checks; uncertain or crossed boundaries
  stop that source for manual review.
- A source with changed chunks referenced by memory links, promotions or stored
  memory-job proposals is blocked before replacement. R30 does not silently
  remap or erase those citations. Unreferenced sources can still finish; a blocked
  source produces a nonzero exit and requires a separate citation-review change.
  Dry-run estimates processing; it cannot prove the final chunk/reference mapping
  without performing conversion, so some blockers appear only on apply.
- Refreshes are serialized per source and reject unfinished ingestion. Brief
  transaction locks protect citation checks and replacement; lock contention
  fails after five seconds. No container stop/start is built into the command.
- Postgres commits a pending-projection checkpoint before indexing. OpenSearch
  receives current chunks first, then removes obsolete hits for that exact source
  and scope. A failed search write is reported as pending, not successful or rolled
  back. Rerun the same command to retry projection without repeating completed
  conversion/embedding work. This is not a cross-database atomic transaction.
- Missing or wrong-count document projections are repaired on subsequent automatic
  runs. Use `--reindex` explicitly for other suspected projection corruption.
  No global index deletion, orphan-source cleanup, or memory-index operation runs.
- Dimension changes fail before chunk replacement unless the Postgres vector
  schema and configured document index are already compatible. R30 does not
  perform vector-schema migrations or change live configuration.

Exit 0 means selected sources completed/skipped (or the dry-run succeeded), not
that retrieval quality has improved. Exit 1 includes failed sources; successful
sources remain committed. If zero active sources are found, the command reports
zero; it cannot restore source records you previously cleared from Postgres.

## Verification and rollback

See `VERIFICATION.txt` for offline tests and live-test limits. After the first
one-source refresh, inspect the direct document-search API and citation text,
require OpenSearch backend diagnostics, and rerun your existing private evaluator
with a new report filename. Keep source-level expectations; review labels for
changed chunk IDs. No live benchmark gain is claimed.

The command is opt-in; removing its eight new files and rebuilding stops future
refreshes but does not undo completed data changes. A failed pre-commit refresh
leaves old Postgres chunks intact. After a committed refresh, retry pending search
projection with the same command. Restoring an earlier corpus requires a reviewed
data restore, not simply rolling back Python code. Original uploads, original
conversion files and private pre-change snapshots are retained.

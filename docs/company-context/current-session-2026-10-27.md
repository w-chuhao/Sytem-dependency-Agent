# Stored-document RAG refresh — October 27, 2026

The user requested a reusable command to apply ingestion-pipeline improvements
to existing documents without clearing databases or uploading files again.
Earlier clearing instructions were narrowed by the user to Postgres/OpenSearch;
Neo4j clearing was explicitly unwanted. No clearing command was executed here.

The prepared [R30 transfer](../../output/transfers/company_evidence_rag_refresh_r30_2026-10-27/README.md)
adds eight new production modules over R29. It is not a full/cumulative package.
The current company snapshot plus R22–R29 overlays were inspected and used for
an offline reconstructed application test. The live company source, data and
deployment were not accessed or refreshed.

Routine commands after installation:

```bash
docker compose exec -T backend python -m app.rag_refresh --dry-run
docker compose exec -T backend python -m app.rag_refresh --apply
```

Both default to `default-team`; `--scope-id` and `--source-id` narrow selection.
`--reindex` repairs the document search projection from current Postgres chunks
without conversion/embedding. This command does not operate on the memory index,
Neo4j, sessions, settings, volumes or containers. Its installation still requires
building the shared backend image and recreating backend and both workers.

The first auto run establishes refresh-version checkpoints for active document
sources. Changes to chunk/extraction code and settings trigger preparation from
stored originals or R30 raw-conversion caches; embedding changes reuse chunk text.
Subsequent unchanged completed sources skip. Older normalized conversion artifacts
cannot reconstruct all raw Docling structure, so a first refresh may call the
configured converter again on the retained original. No reinstall is required.

Replacements are prepared before a per-source Postgres transaction. Stable source
IDs and associations remain. Unchanged text/location retains chunk IDs/citations;
changed chunks receive new IDs. Private pre-change snapshots and successful
conversion/embedding caches remain in `.rag-refresh` under the upload volume.
Original conversion artifacts remain unchanged for reviewed-section/draft behavior.

Mixed selections are mapped through original element provenance and content,
never only section numbers. Ambiguous boundaries stop that source. Changed chunks
with persisted memory links, promotion references or memory-job proposals are
blocked for explicit citation review; R30 does not silently remap those references.
Dry-run does not convert documents, so final identity/reference blockers can be
discovered only during apply. Evaluate changed chunk labels separately.

Postgres commits a pending-projection checkpoint before the OpenSearch update.
New search documents are indexed before obsolete IDs for that source/scope are
removed. Failure is nonzero and remains retryable with the same command; successful
sources stay committed. This is not cross-database atomicity. Source/advisory locks
and short citation-write locks guard replacement; run while imports/promotions are
idle. Read-only chat can continue with a brief possible retrieval inconsistency.

Vector-dimension/schema migration, automatic citation repair, regeneration of
memory drafts and recovery of previously cleared source records are outside this
revision. Deployment, live database behavior and RAG quality still need a company
one-source dry-run/apply and existing evaluator comparison. See the package's
VERIFICATION.txt for test counts and environment limitations.

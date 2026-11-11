# Parent and child evidence chunks

Uploaded document content now has a two-level passage structure. Small child
chunks remain the searchable, embedded, citeable units in `evidence_chunks`.
Bounded parent passages live in `evidence_chunk_parents`; each child has an
optional `parent_id`. Document-profile chunks have no parent. Existing chunk
and citation IDs remain unchanged.

Adjacent children share a parent while they remain in the same known section.
For sources without section IDs, page/slide and heading boundaries are used.
A parent is capped at 2,400 characters; long sections therefore receive
multiple parents. Parent metadata records section, heading, page, slide, and
table provenance. Parent passages have no embedding and are not separate search
hits. This avoids large parent passages displacing precise child results.

`searchUploadedEvidence` still returns cited child chunks and now includes
`parentId`. `getEvidenceContext` returns the bounded parent text plus up to two
neighboring cited children on each side, staying within the same parent, active
source, and team scope. Cite a child passage for a factual claim; parent text is
context for interpretation. Legacy chunks with no parent retain the previous
neighbor-window behavior.

## Existing database and documents

Apply the additive migration before deploying the backend or evidence worker:

```text
psql "$POSTGRES_DSN" -f backend/migrations/20261014_evidence_chunk_parents.sql
```

Fresh databases created from `company_frontend_evidence_schema_2560.sql`
already include the table and column. To link previously ingested active
document chunks, run from `backend/`:

```text
python -m app.services.evidence.parent_backfill
python -m app.services.evidence.parent_backfill --apply
```

The first command only counts. The second writes parents and links existing
children using deterministic parent IDs; rerunning it is safe after an
interruption. It does not re-extract, re-chunk, re-embed, or change child IDs.
OpenSearch does not need a new index for this hierarchy because it still indexes
the same child IDs and text; the backend hydrates `parentId` from Postgres.

This implements the parent/child structure and bounded context part of V3.
Document-specific FAQ pairs, incident-field representations, and chapter
summaries are separate future ingestion changes.

# Company evidence RAG R20: OpenSearch search and parent/child passages

Prepared 2026-10-14; amended 2026-10-16 to use the implementation index name
`evidence-chunks-v1`. This is an **additive, non-cumulative** transfer for the
existing company app. The ZIP transports this folder; deploy only the individual
paths in `FILES_TO_COPY.txt`. It contains no dependencies, tests, `.env`, private
cases, reports, credentials, certificates, model weights, data, or `.json` files.
No company checkout, database, OpenSearch server, image, or live result was
accessed or changed while preparing it.

## Required baseline and exact scope

The live checkout must already contain evidence-first R5 through R19 (or
verified equivalent merged behavior), **AI-agent orchestration R6** with
`getEvidenceContext`, and Docling R9 plus the R10 PostgreSQL 18 correction (or
verified equivalents). R20 incorporates no earlier evaluator or Docling
production files. The R19 evaluator remains the comparison tool. If the live
checkout lacks AI-agent R6, apply that separate package first; R20's context
and repository files extend R6. The current `company_code/` snapshot has R19
but is not a fresh live checkout and does not yet include every R6 path.

R20 preserves the company's provider-neutral model client, multi-source memory
draft and promotion behavior, Docling Python settings, AI-agent tool contracts,
TLS, Nexus, and named volumes. The source origins are deliberate: company
`config.py` and `service.py` receive only the new settings/indexing edits; the
repository and context/tool files build on AI-agent R6; retrieval and new
OpenSearch/hierarchy modules come from the locally tested branch. No frontend,
Compose, Dockerfile, model assignment, or dependency file changes.

Exact production paths, also in `FILES_TO_COPY.txt`:

- `backend/app/core/config.py`
- `backend/app/repositories/evidence_repository.py`
- `backend/app/services/ai_agent/tools/evidence_search.py`
- `backend/app/services/evidence/chunk_hierarchy.py`
- `backend/app/services/evidence/context.py`
- `backend/app/services/evidence/opensearch_backfill.py`
- `backend/app/services/evidence/opensearch_trial.py`
- `backend/app/services/evidence/parent_backfill.py`
- `backend/app/services/evidence/retrieval.py`
- `backend/app/services/evidence/service.py`
- `backend/migrations/20261014_evidence_chunk_parents.sql`

The other transfer files are `README.md`, `FILES_TO_COPY.txt`, `preflight.py`,
and `SHA256SUMS.txt`. They are transfer-only; do not copy them into the app.
`SHA256SUMS.txt` is plain text, so nothing must be renamed from `.json`.

## Behavior and limits

New ingestions store small searchable/citeable children linked to bounded
Postgres parent passages. `getEvidenceContext` returns the parent passage and
nearby cited children within the same active source and team scope. The
parent backfill links old chunks without changing child IDs or embeddings.
Apply the additive migration **before starting R20 backend code**.

When configured, OpenSearch indexes the existing active Postgres chunks and
handles BM25 keyword and filtered vector candidate search. The backend combines
the two ranked lists with RRF, then rechecks scope, active status, filters,
chunk text and citations in Postgres. `EVIDENCE_SEARCH_BACKEND=auto` uses
OpenSearch when `OPENSEARCH_URL` is set; `postgres` forces the existing baseline.
Request errors fall back to Postgres; successful empty results stay empty.
There is no cross-encoder reranker, native OpenSearch search pipeline, log index,
memory index, agent-routing change, or live OpenSearch deployment in R20.

## Stage and compare outside the checkout

First verify the real checkout directory. Recent notes mention both
`~/projects/systems` and an older `~/projects/cs-innovation`; neither is proof
of the current location. Stage this ZIP outside that checkout:

```sh
mkdir -p "$HOME/transfer-staging"
unzip /path/to/company_evidence_opensearch_parent_chunks_r20_2026-10-14.zip -d "$HOME/transfer-staging"
TRANSFER_DIR="$HOME/transfer-staging/company_evidence_opensearch_parent_chunks_r20_2026-10-14"
TARGET_REPO="$HOME/projects/systems"  # replace with the verified live checkout
test -d "$TARGET_REPO/backend/app" || exit 1
python3 "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO"

while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Preflight is read-only. It verifies hashes, Python syntax, provider neutrality
and baseline source markers; it cannot prove all revisions were actually
deployed or that the database and OpenSearch are ready. If it fails, resolve
the stated prerequisite before copying. If the live files contain newer or
conflicting edits, merge those paths manually instead of using the copy loop.
In particular, do not replace a newer company `service.py` or `config.py` with
an older local version.

After reviewing the diffs, back up only the listed existing files and copy the
listed paths individually:

```sh
BACKUP_DIR="$HOME/transfer-backups/evidence-r20-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

## Migrate, build, and start with Postgres search

Run from the verified checkout. The migration creates a parent table and one
nullable child foreign key; it does not clear, rewrite, or remove existing
documents. Confirm your normal Postgres backup policy before any schema change.
Keep private `.env` files and named volumes in place. Set
`EVIDENCE_SEARCH_BACKEND=postgres` in the existing private `backend/.env` while
the OpenSearch index is being prepared. Do not paste credentials into this
transfer folder.

```sh
cd "$TARGET_REPO"
docker compose exec -T postgres sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1' \
  < backend/migrations/20261014_evidence_chunk_parents.sql
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker evidence-worker
docker compose ps
docker compose logs --tail=100 backend memory-worker evidence-worker
curl --fail http://127.0.0.1:8000/health
```

Use the configured API port if different. The backend and both workers share
the image. These commands retain Postgres, Neo4j, and evidence-upload volumes.
No reset, volume pruning, data clearing, or re-embedding is required.

Count legacy chunks, then apply the parent links:

```sh
docker compose exec -T backend python -m app.services.evidence.parent_backfill
docker compose exec -T backend python -m app.services.evidence.parent_backfill --apply
```

The second command is idempotent. It leaves document-profile chunks unparented
and preserves existing child/citation IDs. Inspect a known retrieved child with
`getEvidenceContext`; its `parent` should contain surrounding passage text and
its `results` should retain child citation labels. Existing R19 private cases
remain private and should be run as a Postgres baseline before switching search.

## OpenSearch setup

An OpenSearch Python wheel in Nexus does not mean a server is running. First
establish an approved reachable server, version, k-NN/Faiss filtering support,
capacity, and a new evidence index name. The index vector dimension must equal
`AI_EMBEDDING_DIMENSIONS` (currently 2560). This transfer uses Python's standard
library HTTP client and adds no package dependency. Credentials require HTTPS;
keep TLS verification enabled and use a private CA path if needed.

The settings below apply when connecting R20 directly to an existing external
OpenSearch endpoint. **If also applying R21**, follow its main-Compose README
instead: R21 supplies URL, credentials and CA to the app containers, and uses
`evidence-chunks-v1` as the index name. For a separate endpoint, set the
following in the existing private `backend/.env`; the backend and evidence
worker read the same file. Leave search on Postgres during backfill:

```text
EVIDENCE_SEARCH_BACKEND=postgres
OPENSEARCH_URL=https://approved-internal-endpoint
OPENSEARCH_EVIDENCE_INDEX=evidence-chunks-v1
OPENSEARCH_USERNAME=<private value if required>
OPENSEARCH_PASSWORD=<private value if required>
OPENSEARCH_CA_CERT=<private CA path if required>
OPENSEARCH_TIMEOUT_SECONDS=5
```

Recreate the backend and worker after editing their environment, then count
and index active Postgres chunks. The dry run does not contact OpenSearch:

```sh
docker compose up -d --force-recreate --no-deps backend evidence-worker
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill
docker compose exec -T backend python -m app.services.evidence.opensearch_backfill --apply
```

Run the same reviewed R19 cases with `postgres`, then set
`EVIDENCE_SEARCH_BACKEND=opensearch` and recreate the backend to compare
retrieval. Compare answer-bearing passages at ranks 1/5/20, reviewed relevance,
scope/no-answer behavior, citations, and latency. The R19 report's literal
phrase coverage is diagnostic, not proof of semantic relevance; it does not
test live LangGraph tool selection or answer synthesis. After a successful
comparison, `auto` keeps OpenSearch primary whenever its URL is configured.
For a quick search rollback, set the backend back to `postgres` and recreate
it. OpenSearch projection errors do not make a completed Postgres ingestion
job fail; rerun backfill to repair. Backfill does not remove stale OpenSearch
documents, so a clean rebuild uses a new index name.

## Verification and rollback

The 11 production paths passed package hash/syntax/provider checks. Focused
local evidence tests passed (111 passed, 2 skipped). An earlier company/R6
overlay passed 83 focused tests. The final package then restored an R6
operational query method omitted from that overlay; its final R6-plus-R20
overlay passed read-only preflight and Python compilation, but tests could not
be rerun in the current shell because its available Python 3.13 has no pytest.
Every final ZIP member was compared byte for byte with its loose file and all
manifest hashes were verified. These checks are offline; no company database,
OpenSearch endpoint, Nexus image, or model was tested. A separate full local
backend run had one repeatable, unrelated long-term-memory test failure; it
did not affect the focused evidence checks.

To roll back search only, restore `EVIDENCE_SEARCH_BACKEND=postgres` and
recreate backend. To roll back R20 application code, restore the backed-up
production files and rebuild/recreate the shared image and three consumers.
Leave the additive parent table/column in place; old code ignores them. Do not
drop data, clear volumes, or delete the OpenSearch index as part of rollback.

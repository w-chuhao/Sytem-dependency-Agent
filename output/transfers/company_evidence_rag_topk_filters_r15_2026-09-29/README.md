# Evidence-RAG top-K evaluation and structured filters — R15

Date: 2026-09-29  
Family: evidence-first routing and document-profile RAG  
Revision: R15, additive and not cumulative

## Prerequisites

The live company checkout must already contain R5 through R14. In particular,
R8 supplies the precision controls and R10–R14 supply Rank-1 document-only
answer generation and compact diagnostics. Compare all included paths with the
live checkout before copying because the presence of earlier ZIPs does not
prove that they were deployed.

## Changes

- Retrieval accepts only three backend-owned filters: `documentType`,
  `lifecycleStatus`, and ISO `sourceDate` (`YYYY-MM-DD`). SQL remains
  parameterized and evidence remains restricted to active sources in scope.
- Evaluation uses `standaloneRetrievalQuery` when supplied, while the original
  user question remains the answer-generation prompt.
- One retrieval call returns up to five candidates by default. Rank 1 remains
  the only chunk passed to the text model and the only rank used for strict
  source/chunk/citation pass-fail checks.
- Source-labelled cases report Recall@1, Recall@3, Recall@5, expected-source
  rank, and mean reciprocal rank.
- `python -m app.evaluation_test.evidence_rag.runner` runs the private benchmark
  without pytest. Reports and filled cases remain private.

Document type falls back to the existing evidence category slug when explicit
`documentType` metadata is absent. Current slugs include `incident_report` and
`system_profile`. Source-date filtering requires explicit `sourceDate` source
metadata; the backend does not guess it from the upload timestamp or filename.

## Exact included files

- `backend/app/api/evidence_routes.py`
- `backend/app/evaluation_test/evidence_rag/README.md`
- `backend/app/evaluation_test/evidence_rag/__init__.py`
- `backend/app/evaluation_test/evidence_rag/cases.py`
- `backend/app/evaluation_test/evidence_rag/runner.py`
- `backend/app/repositories/evidence_repository.py`
- `backend/app/services/ai_agent/tools/evidence_search.py`
- `backend/app/services/evidence/retrieval.py`
- `backend/app/services/evidence/service.py`
- `FILES_TO_COPY.txt`
- `MANIFEST.sha256`
- `PRE_DEPLOY_CHECK.sh`
- `README.md`

The service and route files preserve the company snapshot's newer multi-source
memory-draft and promotion behavior. This archive contains no tests, filled
`evaluation_cases.json`, sample data, reports, uploaded evidence, migrations,
`.env`, provider settings, credentials, certificates, Compose files, or volume
contents.

## Apply safely

The ZIP is only a convenient way to carry this transfer folder to the company
computer. Do not place the ZIP inside the repository and do not extract it over
the repository. Use either the loose transfer folder or extract the ZIP into a
staging directory outside `/home/coder/projects/cs-innovation`.

1. Set the actual extracted/loose transfer path and target repository path:

   ```sh
   TRANSFER_DIR=/home/coder/transfers/company_evidence_rag_topk_filters_r15_2026-09-29
   TARGET_REPO=/home/coder/projects/cs-innovation
   ```

2. Run the preflight against the target checkout:

   ```sh
   chmod +x "$TRANSFER_DIR/PRE_DEPLOY_CHECK.sh"
   "$TRANSFER_DIR/PRE_DEPLOY_CHECK.sh" "$TARGET_REPO"
   ```

3. Compare every deployable change file with its live counterpart:

   ```sh
   while IFS= read -r path; do
     echo "===== $path ====="
     if [ -f "$TARGET_REPO/$path" ]; then
       diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
     else
       echo "NEW FILE: $TARGET_REPO/$path"
     fi
   done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
   ```

   If a diff contains newer or conflicting live work, merge that file manually
   and do not run the unchanged copy loop for it.

4. When the comparisons are safe, copy only the paths in
   `FILES_TO_COPY.txt` into the repository:

   ```sh
   while IFS= read -r path; do
     install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
   done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
   ```

   This does not copy the ZIP, transfer README, manifest, preflight helper, or
   private data into the repository. Preserve the company-local filled
   `backend/app/evaluation_test/evidence_rag/evaluation_cases.json` and all
   existing reports.

5. Rebuild the shared image and recreate both backend consumers from the target
   repository:

   ```sh
   cd "$TARGET_REPO"
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

Do not add `-v`, prune volumes, replace `.env`, copy credentials, or disable TLS
verification.

## Verify

Run the focused tests already present in the live checkout:

```sh
docker compose exec backend python -m pytest \
  tests/test_evidence_document_rag.py \
  tests/test_evidence_rag_evaluation.py -q
```

Then run the private benchmark without pytest:

```sh
docker compose exec \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=5 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/r15-baseline.json \
  backend python -m app.evaluation_test.evidence_rag.runner
```

The command intentionally exits nonzero when a benchmark case fails. Inspect
the report before treating that as an infrastructure failure. Compare Recall@1,
Recall@3, Recall@5, MRR, answer-span coverage, and insufficient-evidence
accuracy with the R14 baseline. Never move the private report or case file into
Git or another transfer archive.

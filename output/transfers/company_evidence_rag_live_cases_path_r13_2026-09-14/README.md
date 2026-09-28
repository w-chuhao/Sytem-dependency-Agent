# Evidence-RAG live cases path — R13

Date: 2026-09-14  
Scope: additive company evaluator fixture-path correction.

## Revision relationship

This is **R13** in the evidence-first routing and document-profile RAG family.
It is additive, not cumulative, and requires R5 through R12. It preserves the
R10/R11 top-one answer evaluation and R12 compact report.

## Change

The evaluator contract test now validates the private
`evaluation_cases.json`, not `evaluation_cases.sample.json`. When the private
file is intentionally absent in a development environment, that contract test
skips cleanly. The live evaluation still requires the private file and uses the
existing `EVIDENCE_RAG_EVALUATION_CASES` override when supplied.

No test-case schema, retrieval, generation, pass/fail scoring, or report format
changed.

## Included files

- `backend/tests/test_evidence_rag_evaluation.py`
- `backend/app/evaluation_test/evidence_rag/README.md`
- `PRE_DEPLOY_CHECK.sh`

The live test entrypoint is intentionally included because it owns the changed
case-file lookup. This package contains no filled JSON cases, reports, uploaded
evidence, migrations, `.env`, credentials, certificates, provider settings,
Compose files, or volumes.

## Apply

1. Extract outside `/home/coder/projects/cs-innovation`.
2. Compare and merge the two included files.
3. Run:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

Do not add `-v`, replace `.env`, prune volumes, or disable TLS verification.

## Verify

Keep the filled private file at the path supplied by
`EVIDENCE_RAG_EVALUATION_CASES`, then rerun the existing live evaluation
command. The sample file is no longer required.

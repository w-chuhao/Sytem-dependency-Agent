# Evidence-RAG evaluation compatibility repair — R11

Date: 2026-09-10  
Scope: additive repair for the R10 top-one document-answer evaluator in the
company container.

## Revision relationship

This is **R11** in the evidence-first routing and document-profile RAG family.
It requires R5–R10. It does not replace the R10 document-only design.

## Fixes

- `evaluate_case` accepts callers that have not yet supplied an
  `answer_generator`, avoiding a `TypeError` during an incremental merge. Such
  legacy calls use an explicitly marked `compatibility_fallback`; the updated
  live evaluator still passes `DocumentOnlyAnswerGenerator` and makes the real
  configured-model call.
- The test resolves evaluation fixtures from either `backend/app/...` in the
  repository or `/app/evaluation_test/...` in the company container, fixing the
  erroneous `/app/app/evaluation_test/...` lookup.
- The matching evaluator test is intentionally included because this package
  repairs the exact company test failure and is required to enable R10's real
  model-answer path in the live runner.

## Included files

- `backend/app/evaluation_test/evidence_rag/cases.py`
- `backend/tests/test_evidence_rag_evaluation.py`
- `PRE_DEPLOY_CHECK.sh`

No `.env` files, credentials, certificates, migrations, Docker/Compose files,
evidence uploads, reports, or database volumes are included.

## Safe company-machine procedure

1. Extract this ZIP outside the live checkout.
2. Run:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

3. Merge both included Python files after preflight passes.
4. Rebuild and recreate backend consumers:

   ```sh
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

## Verification

```sh
python -m pytest tests/test_evidence_rag_evaluation.py -q
```

Then repeat the existing live command. It should find the case file at
`/app/evaluation_test/evidence_rag/evaluation_cases.json` and generate one
document-only answer from the single Rank-1 result per case.

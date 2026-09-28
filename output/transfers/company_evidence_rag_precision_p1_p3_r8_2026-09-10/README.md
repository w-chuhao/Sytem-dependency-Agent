# Evidence-RAG precision P1–P3 — R8

Date: 2026-09-10  
Scope: additive company overlay for evidence-RAG precision. This package removes
structural retrieval noise, narrows automatic evidence searches, and records
ranking diagnostics for benchmark review.

## Revision relationship

This is **R8** in the evidence-first routing and document-profile RAG family.
It is additive, not cumulative. The company checkout must already contain:

- R5: `company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`
- R6: `company_evidence_rag_evaluation_scope_default_system_report_r6_2026-09-09.zip`
- R7: `company_evidence_rag_optional_source_assertion_r7_2026-09-10.zip`

Do not treat the package as proof of the live checkout state. Compare and merge
each included file with `/home/coder/projects/cs-innovation` before copying.

## Behavior added

- New ingestion does not index heading-only or table-label-only chunks.
- Retrieval filters legacy structural chunks and allows document-profile chunks
  only for explicit owner, author, preparer, version, or effective-date questions.
- A semantic-only candidate below `0.30` is not returned as evidence. Exact
  full-text matches remain eligible.
- Evidence-first investigations search the user's focused wording first and
  retry once with `incident investigation` only after a successful empty result.
  Tool failures are not retried. The automatic agent path requests at most three
  evidence chunks.
- Evidence-RAG reports record chunk type, section, raw scores, candidate source,
  and score margin for each returned result.

Existing indexed structural chunks are filtered at retrieval time. Re-ingest
documents later to prevent such chunks from being created in the first place.

## Included files

- `backend/app/services/evidence/document_processor.py`
- `backend/app/services/evidence/retrieval.py`
- `backend/app/services/ai_agent/langgraph_workflow/nodes.py`
- `backend/app/evaluation_test/evidence_rag/cases.py`
- `PRE_DEPLOY_CHECK.sh`

No tests, `.env` files, credentials, certificates, migrations, Docker/Compose
files, evidence uploads, or database volumes are included. The focused tests
remain in the local source workspace and are intentionally excluded under the
company transfer package-scope rule.

## Safe company-machine procedure

1. Extract this ZIP outside the live checkout.
2. Compare the four included Python files with the live checkout. Merge newer
   live changes; do not blindly overwrite provider, routing, or evaluator work.
3. From the extracted folder, run:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

4. Copy only the included Python files after the preflight passes.
5. Rebuild the shared backend image and recreate both consumers:

   ```sh
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

Do not add `-v`, prune volumes, replace `.env`, or disable TLS verification.

## Verification

1. Run the safe evaluator contract check:

   ```sh
   python -m pytest tests/test_evidence_rag_evaluation.py -q
   ```

2. Run the filled company-local benchmark with its existing report path and
   compare it with the pre-R8 baseline. Inspect `retrievalDiagnostics` for each
   result before changing the `0.30` semantic floor.

3. Re-ingest one disposable or duplicate document containing an empty heading
   followed by a real mitigation section. Confirm the empty heading does not
   return as evidence, while the mitigation content does.

4. Ask an operational evidence question. Confirm the first `searchUploadedEvidence`
   trace uses the user's wording and has `limit: 3`. A fallback is valid only
   after a successful zero-result primary search.


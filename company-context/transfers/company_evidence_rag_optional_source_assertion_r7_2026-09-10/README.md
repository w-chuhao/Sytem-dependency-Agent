# Company evidence-RAG optional source assertion overlay — R7

Date: 2026-09-10  
Family: evidence-first routing and document-profile RAG  
Revision: R7, additive

## Prerequisites

This package requires R5 and R6:

- `company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`
- `company_evidence_rag_evaluation_scope_default_system_report_r6_2026-09-09.zip`

R7 is not cumulative. It does not replace the R5 routing/evidence-classification
surface or R6 sample dataset and scope-default behavior.

## Purpose

R7 supports an evidence-RAG evaluation workflow where the expected source is
not known in advance:

- Answer cases may use `"expectedSourceIds": []`.
- Answer-span assertions remain required, so discovery-mode cases still test
  retrieved evidence rather than accepting arbitrary results.
- The report retains `returnedSourceIds` and `returnedSystemIds` so a reviewer
  can promote a correct returned source into a later strict assertion.
- Source recall at ten counts only answer cases that have non-empty expected
  source IDs. Console output labels discovery cases `source=not-asserted`.

## Included files

- `backend/app/evaluation_test/evidence_rag/cases.py`
- `backend/app/evaluation_test/evidence_rag/README.md`
- `backend/tests/test_evidence_rag_evaluation.py`
- `PRE_DEPLOY_CHECK.sh`

The pytest file is included because it is tightly coupled runtime evaluation
logic: it computes the source-recall denominator and displays the
`source=not-asserted` result. No filled `evaluation_cases.json`, sample JSON,
source IDs, uploaded evidence, `.env`, credentials, TLS material, migrations,
or named-volume data are included.

## Apply safely

1. Extract outside the live checkout, compare the three included backend paths
   with `/home/coder/projects/cs-innovation`, and merge newer live work.
2. Run the preflight before copying files:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

3. Copy the included backend files only. Preserve the company-local
   `backend/app/evaluation_test/evidence_rag/evaluation_cases.json` unchanged.
4. Rebuild the shared backend image and recreate its consumers:

   ```sh
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

   Do not use `-v`, alter named volumes, replace `.env`, or disable TLS.

## Use and verify

For a new answer case, leave the source assertion empty initially:

```json
"expectedSourceIds": []
```

Run the benchmark and inspect `returnedSourceIds` in the report. If the
retrieved source is correct, add its ID to that case's `expectedSourceIds` and
run again. The initial discovery run does not count toward source recall; the
reviewed follow-up run does.

Run the focused evaluator tests and then the opt-in live benchmark:

```sh
docker compose exec backend python -m pytest tests/test_evidence_rag_evaluation.py -q
docker compose exec -e RUN_EVIDENCE_RAG_EVALUATION=1 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/aps-baseline-r7.json \
  backend python -m pytest tests/test_evidence_rag_evaluation.py -q -rA
```

The live benchmark's nonzero exit status means one or more benchmark cases
failed; it does not itself indicate a container or provider failure.

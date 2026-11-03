# Company evidence-RAG evaluation scope-default and system-report overlay — R6

Date: 2026-09-09  
Family: evidence-first routing and document-profile RAG  
Revision: R6, additive

## Prerequisites

This package requires the current R5 package:

- `company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`

R5 already includes the evidence-RAG evaluator baseline. R6 is not cumulative
and does not replace R5, its graph-chat routing files, provider-neutral client,
or evidence-review UI.

## Purpose

R6 makes the company-local evidence-RAG benchmark easier to use without
placing internal evidence identifiers in a transfer:

- Adds a placeholder-only eight-case V2-ready sample dataset.
- Lets the benchmark default to the existing `default-team` scope when neither
  an environment override nor a dataset `scopeId` is supplied.
- Keeps every sample case unfiltered by system ID while recording the confirmed
  system associations returned by retrieval as `returnedSystemIds`.
- Prints those returned associations in the per-case console output and saves
  them in the optional JSON report.

The included test file is intentional: it is required for the no-`scopeId`
runner behavior and verifies the returned-system-ID contract.

## Included files

- `backend/app/evaluation_test/evidence_rag/cases.py`
- `backend/app/evaluation_test/evidence_rag/evaluation_cases.sample.json.txt`
- `backend/app/evaluation_test/evidence_rag/README.md`
- `backend/tests/test_evidence_rag_evaluation.py`
- `PRE_DEPLOY_CHECK.sh`

The package deliberately does **not** include `evaluation_cases.json`, real
source IDs, answer spans, credentials, `.env`, model settings, certificates,
migrations, uploaded documents, or volumes.

The `.txt` suffix is deliberate so transfer gateways that block JSON files can
accept the archive. Rename only the sample back to `.json` after extracting it
on the company machine.

## Apply safely

1. Extract this ZIP outside the live checkout. Compare every included path
   against `/home/coder/projects/cs-innovation` and merge newer live work; do
   not blindly overwrite it.
2. Run the preflight before copying files:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

3. Copy the included `backend/` files into the same paths in the live checkout.
   Preserve any existing, filled
   `backend/app/evaluation_test/evidence_rag/evaluation_cases.json`.
4. This package changes no running service behavior. Rebuild or recreate the
   backend only if the company deployment workflow requires source changes to
   be reflected in its backend container:

   ```sh
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

   Do not add `-v`, replace `.env`, alter TLS, or change named volumes.

## Use and verify

Create the local dataset only if one does not already exist:

```sh
mv backend/app/evaluation_test/evidence_rag/evaluation_cases.sample.json.txt \
  backend/app/evaluation_test/evidence_rag/evaluation_cases.sample.json
cp backend/app/evaluation_test/evidence_rag/evaluation_cases.sample.json \
  backend/app/evaluation_test/evidence_rag/evaluation_cases.json
```

Replace every `<...>` placeholder with values retrieved from the local company
evidence service. Keep `systemIds` as `[]` when you want unfiltered retrieval.

Run the contract and live benchmark from the live checkout:

```sh
docker compose exec backend python -m pytest tests/test_evidence_rag_evaluation.py -q
docker compose exec -e RUN_EVIDENCE_RAG_EVALUATION=1 \
  -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/v1-baseline.json \
  backend python -m pytest tests/test_evidence_rag_evaluation.py -q -rA
```

The live run is strict: a nonzero pytest exit indicates benchmark case failures,
not necessarily a container/provider failure. Compare passed cases, source
recall at ten, answer-span coverage, and `returnedSystemIds` across runs.

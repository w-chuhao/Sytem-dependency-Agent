# Evidence-RAG top-one document-answer evaluation — R10

Date: 2026-09-10  
Scope: additive company overlay that replaces the retrieval-only evaluator with
a document-only Rank-1 answer simulation.

## Revision relationship

This is **R10** in the evidence-first routing and document-profile RAG family.
It is additive, not cumulative, and requires R5 through R9. R9's report fields
remain useful, but R10 replaces its `generation: not_run` behavior with a real
configured-model generation call.

## Behavior added

- The evaluator issues one retrieval query with `limit=1` and records only its
  Rank-1 chunk.
- The configured application text model receives the user question and that
  chunk alone, producing a concise cited, evidence-grounded answer.
- Graph/dependency, memory, and other tools do not run in this evaluator.
- Reports and console output show the retrieved chunk beside the generated
  answer. Positive-case expected answer spans are checked against the generated
  answer; no-evidence cases require an explicit model abstention.

The report contains internal evidence and model output. Keep it private and do
not commit it or include it in another transfer archive.

## Included files

- `backend/app/evaluation_test/evidence_rag/__init__.py`
- `backend/app/evaluation_test/evidence_rag/cases.py`
- `backend/app/evaluation_test/evidence_rag/README.md`
- `PRE_DEPLOY_CHECK.sh`

No tests, `.env` files, credentials, certificates, migrations, Docker/Compose
files, evidence uploads, reports, or database volumes are included.

## Safe company-machine procedure

1. Extract this ZIP outside the live checkout.
2. Run the preflight:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

3. Merge only the three evaluator files after the preflight passes.
4. Rebuild and recreate the backend consumers:

   ```sh
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

Do not add `-v`, prune volumes, replace `.env`, or disable TLS verification.

## Verification

```sh
python -m pytest tests/test_evidence_rag_evaluation.py -q
```

Run the filled private benchmark with `EVIDENCE_RAG_EVALUATION_REPORT` set and
inspect, for each case, `retrievedEvidence[0].text` followed by
`generation.answer`. Use short factual expected-answer phrases because a valid
model answer may paraphrase its evidence.

# Evidence-RAG evaluation visibility — R9

Date: 2026-09-10  
Scope: additive company overlay for inspecting actual retrieval output during a
private evidence-RAG benchmark.

## Revision relationship

This is **R9** in the evidence-first routing and document-profile RAG family.
It is additive, not cumulative. The company checkout must already contain R5,
R6, R7, and R8 from this family. In particular, R8 provides the ranking fields
that this revision displays.

Compare and merge the included evaluator files with
`/home/coder/projects/cs-innovation`; do not blindly overwrite local evaluator
or provider work.

## Behavior added

- Each evaluation result records `question`, `retrievalQuery`, and a ranked
  `retrievedEvidence` audit list containing the exact returned chunk text plus
  source, citation, metadata, and ranking scores.
- Console output prints a readable 500-character excerpt for every returned
  chunk. The private JSON report preserves the full returned text for exact
  before/after comparison.
- Every retrieval-only result states `generation.status: "not_run"`. This is
  intentional: this benchmark does not call the answer-generation model, so it
  never presents retrieved evidence as a generated answer.
- The evaluator README explains how to interpret semantic, lexical, hybrid,
  candidate-source, and score-margin fields.

The saved report contains internal evidence. Keep it in the existing private
`evidence_uploads` volume or another approved private location; do not commit
it or include it in a transfer archive.

## Included files

- `backend/app/evaluation_test/evidence_rag/cases.py`
- `backend/app/evaluation_test/evidence_rag/README.md`
- `PRE_DEPLOY_CHECK.sh`

No tests, `.env` files, credentials, certificates, migrations, Docker/Compose
files, evidence uploads, reports, or database volumes are included.

## Safe company-machine procedure

1. Extract this ZIP outside the live checkout.
2. Run its preflight against the company checkout:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

3. Merge only the two included evaluator files after the preflight passes.
4. Rebuild the backend image and recreate its consumers:

   ```sh
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

Do not add `-v`, prune volumes, replace `.env`, or disable TLS verification.

## Verification

```sh
python -m pytest tests/test_evidence_rag_evaluation.py -q
```

Then run the filled private benchmark with `EVIDENCE_RAG_EVALUATION_REPORT`
set. Compare `retrievedEvidence` between reports for the same case and query.
Do not compare `hybridScore` as an absolute confidence value; use it alongside
the returned text, rank, candidate source, and score margin.

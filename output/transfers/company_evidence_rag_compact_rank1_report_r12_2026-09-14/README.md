# Evidence-RAG compact Rank-1 report — R12

Date: 2026-09-14  
Scope: additive company evaluator presentation update.

## Revision relationship

This is **R12** in the evidence-first routing and document-profile RAG family.
It is additive, not cumulative, and requires R5 through R11. It preserves
R10/R11 top-one retrieval, document-only generation, and evaluation behavior;
only the saved report and console presentation are simplified.

## Behavior

Each case now displays only the comparison needed for review:

- question and expected answer;
- the single Rank-1 chunk passed to answer generation;
- its source ID, chunk ID, filename, citation, and section;
- semantic, lexical, and hybrid scores;
- generated answer; and
- a reason or generation error only when applicable.

The saved JSON no longer duplicates internal ranking diagnostics, returned-ID
lists, system associations, or span-similarity structures in every case. These
presentation changes do not alter retrieval, generation, or pass/fail scoring.

## Included files

- `backend/tests/test_evidence_rag_evaluation.py`
- `backend/app/evaluation_test/evidence_rag/README.md`
- `PRE_DEPLOY_CHECK.sh`

The test file is intentionally included because it is the live evaluator
entrypoint and owns report formatting. No filled evaluation cases, reports,
uploaded evidence, `.env`, credentials, certificates, model configuration,
migrations, Compose files, or volumes are included.

## Apply

1. Extract outside `/home/coder/projects/cs-innovation`.
2. Compare and merge the two included files with the live checkout.
3. Run:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

Do not add `-v`, replace `.env`, prune volumes, or disable TLS verification.

## Verify

Run the existing live evaluation command. The console and saved
`aps-baseline.json` should show `expectedAnswer`, `retrievedRank1`, and
`generatedAnswer` for every case. The Rank-1 object should contain only its
source/location fields, exact text, and semantic/lexical/hybrid scores.

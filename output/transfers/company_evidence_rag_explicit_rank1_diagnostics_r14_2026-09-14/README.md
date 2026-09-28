# Evidence-RAG explicit Rank-1 diagnostics — R14

Date: 2026-09-14  
Scope: additive company evaluator report-visibility update.

## Revision relationship

This is **R14** in the evidence-first routing and document-profile RAG family.
It is additive, not cumulative, and requires R5 through R13. It preserves the
R10/R11 Rank-1 document-only evaluation, the R12 compact report, and the R13
private live-case path.

This archive is the prepared deployment candidate. Its presence in the local
transfer collection does not confirm that R14 has been applied to the live
company checkout.

## Change

Every compact JSON case now exposes these top-level fields:

- `returnedSourceId`
- `semanticScore`
- `lexicalScore`
- `hybridScore`

When retrieval returns no Rank-1 chunk, all four fields are explicitly `null`.
The console report likewise prints the returned source ID and all three scores,
using `none` and `unavailable` when nothing was retrieved. Existing
`retrievedRank1` details remain unchanged.

This revision changes report presentation only. It does not change retrieval,
generation, scoring, pass/fail behavior, case-file schema, or model settings.

## Included files

- `backend/tests/test_evidence_rag_evaluation.py`
- `backend/app/evaluation_test/evidence_rag/README.md`
- `PRE_DEPLOY_CHECK.sh`

The pytest file is included because it is the live evaluator entrypoint and
owns report formatting. The package contains no filled evaluation cases,
reports, uploaded evidence, `.env`, credentials, certificates, provider
settings, migrations, Compose files, or volumes.

## Apply

1. Extract outside `/home/coder/projects/cs-innovation`.
2. Compare and merge the two included backend files with the live R13 files.
3. From the extracted R14 folder, run:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

4. Rebuild the shared backend image and recreate both consumers:

   ```sh
   cd /home/coder/projects/cs-innovation
   docker compose build --no-cache backend
   docker compose up -d --force-recreate --no-deps backend memory-worker
   ```

Do not add `-v`, replace `.env`, prune volumes, or disable TLS verification.

## Verify

Run the existing live evaluation command. Every saved JSON case should now
show the four explicit diagnostics. A no-result case should resemble:

```json
{
  "returnedSourceId": null,
  "semanticScore": null,
  "lexicalScore": null,
  "hybridScore": null,
  "retrievedRank1": null
}
```

When Rank 1 exists, the source ID and scores contain the values from that
retrieved evidence item.

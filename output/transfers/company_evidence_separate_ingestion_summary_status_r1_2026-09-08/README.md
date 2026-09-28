# Separate evidence-ingestion and AI-summary status messages — company overlay

Date: 2026-09-08  
Scope: frontend-only evidence-import status placement.

## What this changes

The previous evidence-import hook used one shared status and error state for
previewing, evidence ingestion, AI draft generation, and memory promotion. A
completed memory-promotion message could therefore replace the evidence
ingestion message and appear at the bottom of the whole panel.

This overlay keeps two independent status/error streams:

- Evidence preview and ingestion progress remain directly below the ingestion
  controls.
- AI draft generation and memory-promotion progress appear directly below the
  editable Summary field in the long-term-memory section.

It changes no backend routes, job polling cadence, provider configuration,
database data, evidence contents, or named volumes.

## Included files

- `frontend/src/hooks/useEvidenceImport.ts`
- `frontend/src/components/import/EvidenceImportPanel.tsx`
- `PRE_DEPLOY_CHECK.sh`

The panel file includes the current R5 evidence-review UI. Apply this overlay
after R5, or merge it carefully if the live panel contains newer edits.

## Safe company-machine procedure

1. Extract this ZIP outside `/home/coder/projects/cs-innovation`.
2. Compare the two included files with the live checkout. Preserve newer live
   changes when merging.
3. Run the package preflight:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

4. From the live checkout, rebuild and recreate the frontend only:

   ```sh
   docker compose build --no-cache frontend
   docker compose up -d --force-recreate --no-deps frontend
   ```

Do not add `-v`, prune volumes, replace `.env`, or change TLS settings.

## Verification

1. Confirm evidence ingestion and wait for its `ingestion complete` message.
   It must remain below the ingestion controls.
2. Generate an AI memory draft, then promote it. The `Memory promotion
   completed` message must appear below the Summary field and must not replace
   the ingestion message.
3. Force or observe an ingestion/promotion failure. Its error must stay in the
   corresponding section.

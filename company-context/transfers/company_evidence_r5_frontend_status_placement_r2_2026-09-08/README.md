# R5 evidence-review frontend + separated operation statuses — R2

Date: 2026-09-08  
Scope: consolidated frontend-only replacement for the earlier standalone status overlay.

## Why this replaces the earlier status ZIP

The earlier status-only ZIP overwrote `EvidenceImportPanel.tsx` without
including the companion R5 evidence-review CSS. Although its panel source kept
R5's unavailable-classification and extracted-preview markup, that deployment
shape was unnecessarily fragile. This R2 package is the complete frontend unit
for these related changes.

It includes:

- R5's neutral unavailable-classification message and extracted-preview styles;
- R5-compatible section-review panel behavior;
- independent evidence-ingestion and AI-summary status/error streams;
- ingestion status below ingestion controls and promotion status below Summary.

It does not change backend services, provider configuration, evidence data,
database data, Compose files, TLS, or named volumes.

## Included files

- `frontend/src/hooks/useEvidenceImport.ts`
- `frontend/src/components/import/EvidenceImportPanel.tsx`
- `frontend/src/styles/controls.css`
- `PRE_DEPLOY_CHECK.sh`

## Apply this package instead of the earlier status-only ZIP

1. Extract this ZIP outside `/home/coder/projects/cs-innovation`.
2. Compare all three included files with the live checkout. Merge any newer
   live changes; do not copy an older file over newer work blindly.
3. Run the preflight:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

4. From the live checkout, rebuild and recreate only the frontend:

   ```sh
   docker compose build --no-cache frontend
   docker compose up -d --force-recreate --no-deps frontend
   ```

Do not add `-v`, prune volumes, replace `.env`, or modify TLS settings.

## Verification

1. On a malformed mixed-DOCX classification, confirm the neutral unavailable
   message and extracted preview still render; do not see `0% confidence`.
2. Confirm evidence ingestion. Its progress/completion message stays beneath
   the ingestion controls.
3. Generate a summary and promote it. Its draft/promotion message appears below
   Summary and does not replace the ingestion message.

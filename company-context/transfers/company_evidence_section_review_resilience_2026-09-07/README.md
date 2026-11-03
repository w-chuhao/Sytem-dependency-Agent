# Evidence section review resilience — company overlay

Date: 2026-09-07  
Scope: additive uploaded-evidence DOCX review improvement.

## What this changes

For mixed DOCX uploads, the configured AI model continues to propose a category
for every heading-bounded section. If that response is malformed, incomplete,
or the model call fails, the upload preview remains usable:

- the section stays included and reviewable;
- its category is left empty for the user to choose;
- the UI says that the AI suggestion is unavailable rather than displaying a
  misleading `0% confidence` value;
- the backend logs only the failure class and stage, never uploaded document
  text or model output.

Each review card also has a collapsed, deterministic `Extracted preview` of at
most 360 characters. This does not alter the full document text, evidence
chunks, embeddings, citations, or retrieval behavior. The classification
sample sent to the model is reduced from 2,000 to 1,200 characters per section.

## Included files

- `backend/app/services/evidence/service.py`
- `frontend/src/components/import/EvidenceImportPanel.tsx`
- `frontend/src/styles/controls.css`

No tests, AI clients, provider settings, `.env` files, Compose files,
certificates, migrations, upload data, or named-volume definitions are included.

## Apply safely on the company machine

1. Compare the three included files with the live checkout before copying. This
   archive is based on the 2026-09-01 company snapshot with this focused
   overlay; it is not evidence that the running checkout has no newer changes.
2. Copy only these three files. Preserve the live provider-neutral AI client,
   configured model assignments, TLS/Nexus settings, credentials, and all named
   volumes.
3. Rebuild the shared backend image and the changed frontend, then recreate all
   consumers of the changed code:

   ```powershell
   docker compose build --no-cache backend frontend
   docker compose up -d --force-recreate --no-deps backend memory-worker frontend
   ```

   Do not add `-v` or run a volume cleanup command.

4. Verify the deployed source and built frontend:

   ```powershell
   docker compose exec backend sh -lc 'grep -n "classificationStatus\|SECTION_PREVIEW_CHARACTER_LIMIT" /app/app/services/evidence/service.py'
   docker compose exec frontend sh -lc 'grep -R -o "AI category suggestion unavailable\|Extracted preview" /app/dist 2>/dev/null | head'
   ```

## Manual acceptance check

Upload a mixed DOCX that previously showed an unreadable classification. The
section should show a neutral unavailable-suggestion message, an optional short
preview, editable category choices, and the normal confirm-and-ingest action.
Choose a category manually and verify the resulting child evidence source is
queued and indexed. A valid AI classification should still show its category
suggestion and confidence.

## Compatibility note

This overlay deliberately does not rely on JSON-mode support from the company
gateway. It makes malformed JSON and model-call failures safe for the review
workflow while retaining the current AI suggestion path when it succeeds.

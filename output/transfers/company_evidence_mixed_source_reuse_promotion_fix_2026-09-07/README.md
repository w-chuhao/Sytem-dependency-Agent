# Mixed-source reuse and memory-promotion fix — company overlay

Date: 2026-09-07  
Scope: additive evidence-upload reuse, mixed-DOCX review, and memory-promotion fix.

## Problem fixed

When an uploaded mixed DOCX was reused by checksum, the preview response only
returned the parent source metadata. It omitted the saved review sections and
the confirmed child evidence sources. The UI then selected the mixed parent for
AI memory drafting/promotion. Mixed parents do not own the confirmed system
associations, so promotion correctly failed with:

`Long-term memory requires at least one subject system ID.`

## What this overlay does

- Returns `mixed`, saved public section-review data, and promotion-ready child
  sources whenever a mixed parent is reused.
- Adds one scoped repository query for non-deleted child sources.
- Returns each child source's saved category, status, and confirmed system IDs.
- Lets the existing frontend default memory drafting/promotion to the first
  child source instead of the mixed parent.
- Keeps the earlier review-resilience behavior: malformed, incomplete, or
  failed AI category suggestions remain editable; no misleading zero-confidence
  display is shown; compact section previews are collapsed and bounded.

The full evidence content, chunks, embeddings, citations, source associations,
and promotion validation rules are unchanged. The backend still refuses to
promote any source without a subject system ID.

## Included files

- `backend/app/repositories/evidence_repository.py`
- `backend/app/services/evidence/service.py`
- `frontend/src/components/import/EvidenceImportPanel.tsx`
- `frontend/src/styles/controls.css`

This package supersedes `company_evidence_section_review_resilience_2026-09-07.zip`
for these four paths. Do not copy both versions of the same files. It does not
include tests, AI clients, provider settings, `.env`, Compose files,
certificates, migrations, evidence data, or named-volume definitions.

## Apply safely on the company machine

1. Compare all four files with the live checkout. This package is an additive
   overlay based on the 2026-09-01 company snapshot and does not prove the live
   checkout has no newer changes.
2. Copy only these four files. Preserve the live provider-neutral AI client,
   configured model assignments, TLS/Nexus settings, credentials, and named
   volumes.
3. Rebuild both changed images and recreate their consumers:

   ```powershell
   docker compose build --no-cache backend frontend
   docker compose up -d --force-recreate --no-deps backend memory-worker frontend
   ```

   Do not add `-v` or run volume cleanup/reset commands.

4. Verify the running source and compiled frontend:

   ```powershell
   docker compose exec backend sh -lc 'grep -n "child_sources\|_reused_source_preview" /app/app/repositories/evidence_repository.py /app/app/services/evidence/service.py'
   docker compose exec frontend sh -lc 'grep -R -o "Evidence source for memory promotion" /app/dist 2>/dev/null | head'
   ```

## Manual acceptance check

1. Upload the same mixed DOCX again so its existing checksum source is reused.
2. Confirm the preview identifies it as a mixed document, restores its section
   review, and offers child evidence source(s) for memory promotion.
3. Generate the AI draft from a child source and promote it. The selected child
   must have at least one confirmed system ID; the former parent-source error
   should not occur.
4. If no child sources are returned, do not promote the parent. Inspect the
   existing parent/child records rather than deleting evidence or volumes.

## Compatibility note

No JSON-mode support is required. This overlay is compatible with the company
provider-neutral clients and leaves their configuration untouched.

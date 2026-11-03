# Evidence memory subject systems and mixed-source reuse — R1

Date: 2026-09-08  
Scope: company overlay for reliable mixed-DOCX reuse and long-term-memory subject-system assignment.

## Revision relationship

This is **R1**, the first revision in the evidence-memory subject-systems
family. It is additive and intentionally does not replace the full repository.

It incorporates the current R2 evidence-import frontend files from
`company_evidence_r5_frontend_status_placement_r2_2026-09-08.zip`, including
the separated ingestion and AI-summary status UI. It requires the existing R5
evidence-classification overlay
`company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`
for its provider-neutral classification and routing changes; this package does
not replace the live AI client or provider configuration.

## What this fixes

- Re-uploading a mixed DOCX restores `mixed`, its stored sections, and child
  sources rather than falling back to the single-source review UI.
- The repository exposes `child_sources`, preventing the reuse-path
  `AttributeError`.
- The memory-promotion UI displays subject systems for the selected evidence
  source, prefills stored associations, and lets the reviewer add/remove a
  subject system when the source has none.
- Promotion sends explicit `systemIds`; the backend merges them with persisted
  source associations and rejects an empty subject set before queuing a memory
  job.

## Included files

- `backend/app/api/evidence_routes.py`
- `backend/app/repositories/evidence_repository.py`
- `backend/app/services/evidence/service.py`
- `frontend/src/api/evidenceApi.ts`
- `frontend/src/hooks/useEvidenceImport.ts`
- `frontend/src/components/import/EvidenceImportPanel.tsx`
- `frontend/src/styles/controls.css`
- `PRE_DEPLOY_CHECK.sh`

## Safe company-machine procedure

1. Extract this archive outside `/home/coder/projects/cs-innovation`.
2. Compare every included file with the live checkout and deliberately merge
   newer live edits. Do not copy `.env`, certificates, credentials, or volumes.
3. Run the preflight from the extracted folder:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

4. From the live checkout, rebuild and recreate the affected services:

   ```sh
   docker compose build --no-cache backend frontend
   docker compose up -d --force-recreate --no-deps backend memory-worker frontend
   ```

Do not add `-v`, prune volumes, replace `.env`, or disable TLS verification.

## Verification

1. Upload the same mixed DOCX twice before confirmation. Both previews must
   show **Review document sections**, not the single-source system manager.
2. Confirm a mixed document, select a child under **Evidence source for memory
   promotion**, and verify **Subject systems for this memory** shows its stored
   related systems.
3. For a source with no stored relation, add one subject system in the summary
   panel. Promotion must queue successfully and its resulting memory proposal
   must contain that system ID.

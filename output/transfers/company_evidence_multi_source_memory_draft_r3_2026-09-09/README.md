# Evidence multi-source memory draft — R3

Date: 2026-09-09  
Scope: company overlay for generating a single reviewed memory draft from the
relevant child sources of a mixed evidence document.

## Revision relationship

This is **R3** in the evidence-memory subject-systems and mixed-source reuse
family. It is additive and intentionally not a complete repository transfer.

It requires these existing overlays in the live checkout:

- `company_evidence_memory_subject_systems_r1_2026-09-08.zip` (R1)
- `company_evidence_memory_summary_system_ids_r2_2026-09-09.zip` (R2)
- `company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip` (R5 classification)

R3 is not cumulative. Compare and deliberately merge newer live edits rather
than copying blindly.

## What this fixes

- For a mixed document, every detected child evidence source is selected by
  default for the memory draft. The reviewer can exclude irrelevant children.
- The draft receives separate, category-aware input from each selected source,
  so a small incidental child source does not silently become the only input.
- Confirmed system IDs are collected from every selected source and remain
  identity context only; they must not create unsupported facts in the summary.
- Promotion retains every selected source as an evidence reference and unions
  their confirmed system IDs with the explicitly reviewed subject systems.

## Included files

- `backend/app/api/evidence_routes.py`
- `backend/app/services/evidence/service.py`
- `frontend/src/api/evidenceApi.ts`
- `frontend/src/hooks/useEvidenceImport.ts`
- `frontend/src/components/import/EvidenceImportPanel.tsx`
- `PRE_DEPLOY_CHECK.sh`

The focused regression test is available in the company snapshot at
`backend/tests/test_evidence_service.py`, but is intentionally excluded from
this ZIP under the transfer package-scope rule.

## Safe company-machine procedure

1. Extract this ZIP outside `/home/coder/projects/cs-innovation`.
2. Compare each included file with the live checkout and merge newer live
   changes deliberately. Do not copy `.env`, certificates, credentials,
   provider configuration, or named volumes.
3. Run the preflight from the extracted folder:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

4. From the live checkout, run the focused test if that snapshot file is
   available, then rebuild the backend/frontend image and recreate both shared
   backend consumers:

   ```sh
   python -m pytest backend/tests/test_evidence_service.py -q
   docker compose build --no-cache backend frontend
   docker compose up -d --force-recreate --no-deps backend memory-worker frontend
   ```

Do not add `-v`, prune volumes, replace `.env`, or disable TLS verification.

## Verification

1. Confirm a mixed DOCX with at least two child sources. In **Evidence sources
   included in memory draft**, both children must appear selected by default.
2. Generate a draft with both selected. The result must use evidence from both
   categories as applicable, while treating their confirmed system IDs only as
   identity context.
3. Exclude an unrelated child and generate again. The excluded source must not
   contribute to the draft or its promotion references.
4. Promote the reviewed draft. Verify the queued proposal contains every
   selected evidence-source reference and the union of their confirmed subject
   systems.

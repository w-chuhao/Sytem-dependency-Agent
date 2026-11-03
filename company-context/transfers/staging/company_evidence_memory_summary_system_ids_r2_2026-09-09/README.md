# Evidence memory summary system IDs — R2

Date: 2026-09-09  
Scope: company overlay ensuring confirmed evidence associations consistently
drive AI memory summaries and final promotion.

## Revision relationship

This is **R2** in the evidence-memory subject-systems and mixed-source reuse
family. It is additive and intentionally not a full repository replacement.

It requires `company_evidence_memory_subject_systems_r1_2026-09-08.zip` (R1),
which provides persisted evidence-source associations, the explicit promotion
system-ID API contract, and mixed-source reuse support. It also requires the
existing R5 evidence-classification overlay:
`company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08.zip`.

This package is not cumulative: apply it only after those prerequisites are
present in the live checkout, merging any newer live edits deliberately.

## What this fixes

- The memory-draft service reads the source's confirmed system associations and
  gives those stable IDs to the synthesis prompt as identity context.
- The UI does not enable **Generate AI draft** until evidence confirmation has
  persisted those associations.
- The promotion-system selection now refreshes when the confirmed source IDs
  change, avoiding the previous React state-timing gap.
- Candidate detection matches both stable `systemId` values and display names
  appearing in the uploaded evidence.

## Included files

- `backend/app/services/evidence/service.py`
- `backend/tests/test_evidence_service.py`
- `frontend/src/components/import/EvidenceImportPanel.tsx`
- `PRE_DEPLOY_CHECK.sh`

## Safe company-machine procedure

1. Extract this ZIP outside `/home/coder/projects/cs-innovation`.
2. Compare each included file with the live checkout. Merge newer live changes;
   never overwrite `.env`, certificates, credentials, provider configuration,
   or named volumes.
3. Run the preflight:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

4. From the live checkout, run the focused backend test if the environment has
   its normal test dependencies, then rebuild and recreate the backend,
   memory-worker, and frontend:

   ```sh
   python -m pytest backend/tests/test_evidence_service.py -q
   docker compose build --no-cache backend frontend
   docker compose up -d --force-recreate --no-deps backend memory-worker frontend
   ```

Do not add `-v`, prune volumes, replace `.env`, or disable TLS verification.

## Verification

1. Upload evidence that mentions a stable ID such as `payment-api` but not its
   display name. Confirm that it is suggested as a related system.
2. Confirm the related systems. Before confirmation, **Generate AI draft** is
   disabled; afterward, it is enabled.
3. Generate a draft and confirm the summary uses the confirmed system identity
   when relevant. The service receives those IDs as context but must not invent
   unsupported facts.
4. Promote the reviewed summary and verify the resulting memory proposal keeps
   the confirmed IDs.

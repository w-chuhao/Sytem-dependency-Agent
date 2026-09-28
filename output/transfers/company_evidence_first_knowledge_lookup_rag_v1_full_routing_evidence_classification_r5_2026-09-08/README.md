# Evidence-first knowledge lookup + RAG v1 + resilient evidence classification — R5

Date: 2026-09-08  
Scope: consolidated company overlay for the full R4 graph-chat/RAG-v1 routing set and mixed-DOCX evidence classification.

## Why R5 exists

The deployed evidence classifier logged a successful DeepSeek response with
`finish_reason=stop`, but could not parse its response. The old review UI then
displayed a misleading `0% confidence`. This was not an output-token
truncation: the classification call was not requesting JSON mode, and the
previous R4 archive intentionally did not include the evidence-review files.

R5 keeps R4's complete routing and document-profile RAG-v1 source set, then
adds a matched provider-neutral client, evidence service, and review UI change:

- Classification uses the OpenAI-compatible JSON-object mode and a 4,096-token
  limit only for `evidence document section classification`.
- A DOCX is classified in batches of at most eight sections. A malformed or
  schema-invalid batch gets one contract-repair retry.
- Every accepted response must contain exactly one valid result for every
  requested section ID. A failed batch remains manually reviewable.
- The UI shows a neutral unavailable-suggestion message with no synthetic
  confidence value and provides a short extracted preview.
- R4's evidence-first routing and document-profile RAG-v1 files are retained
  unchanged as one compatible routing surface.

This is an additive overlay, not a full repository replacement. It does not
contain `.env`, certificates, credentials, Compose files, migrations, upload
data, or volumes. It must be merged with any newer live edits after comparison.

## Included files

- Full R4 routing and document-profile RAG-v1 set under `backend/app/services`
  (13 files): graph-chat routing, LangGraph state/workflow, document processor,
  and retrieval.
- `backend/app/services/ai_model/ai_clients.py`
- `backend/app/services/evidence/service.py`
- `frontend/src/components/import/EvidenceImportPanel.tsx`
- `frontend/src/styles/controls.css`
- `PRE_DEPLOY_CHECK.sh`

## Safe company-machine procedure

1. Extract R5 outside the live checkout and compare every included path with
   `/home/coder/projects/cs-innovation`. Do not overwrite newer live work;
   merge it deliberately.
2. Copy the included files only. Preserve the live provider assignments,
   `.env`, TLS/Nexus settings, credentials, and named volumes.
3. From the extracted R5 folder, run:

   ```sh
   chmod +x PRE_DEPLOY_CHECK.sh
   ./PRE_DEPLOY_CHECK.sh /home/coder/projects/cs-innovation
   ```

   Do not rebuild if it fails. Resolve the reported active-source mismatch
   first.
4. From `/home/coder/projects/cs-innovation`, rebuild both backend consumers
   and the changed frontend:

   ```sh
   docker compose build --no-cache backend frontend
   docker compose up -d --force-recreate --no-deps backend memory-worker frontend
   ```

   Do not add `-v`, prune volumes, replace `.env`, or disable TLS verification.

## Required verification

1. Confirm the backend logs this on a mixed DOCX preview:

   ```text
   evidence document section classification ... max_output_tokens=4096 json_mode=True
   ```

2. Upload a document with more than eight headings. The preview must remain
   usable if one batch is malformed; valid batches remain suggested and failed
   batches have editable blank categories.
3. Force a malformed model response if the gateway test facility permits it.
   Verify one retry occurs, then the UI says `AI category suggestion
   unavailable` without `0% confidence`.
4. Ask the evidence-first question from R4. Its graph-chat `toolTrace` must
   include `searchUploadedEvidence`; answers without matching indexed evidence
   must say so rather than inventing policy content.

The package verifies source contracts and provider-neutral imports. Only the
company gateway can prove that its `response_format` implementation accepts
JSON-object mode; if it returns HTTP 400, preserve all batching, validation,
repair, and fallback code, and remove only this classification purpose from the
client's JSON-mode condition while the gateway is corrected.

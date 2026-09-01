# Company context update — reliable memory drafts and current demo script

This additive package belongs with the company/Linux handoff. Apply it after:

1. `company_final_ai_mxbai_evidence_memory_upgrade_2026-08-26/evidence_memory_upgrade/`
2. `../../transfers/company_ai_document_first_safe_operational_read_2026-08-27.zip`

## Included changes

- Reliable long-document memory drafts: source text is chunked, reduced to factual batch notes, then synthesized into the existing four-field memory-draft response.
- Each batch is capped at approximately 12,000 characters. The workflow accepts at most 12 batches and clearly rejects a document beyond that coverage budget.
- One repair retry occurs for empty, length-truncated, malformed, or schema-invalid model output at each draft stage. No memory job or promotion is created when a draft stage fails.
- JSON parsing accepts a Markdown JSON fence or short surrounding preamble while retaining strict memory-type, title, summary, and confidence validation.
- Safe diagnostics contain only counts, stage, and failure class; they never log source document content, credentials, or model reasoning.
- The current prototype video narration, including CSV graph import, Graph Chat, document ingestion, evidence-linked system preview, and Graph Chat retrieval after ingestion.

## Company provider contract

The copied `service.py` uses `AITextClient` and `AIEmbeddingClient` names and labels embedding provider metadata as `ai`. Merge it with the company branch; do not replace the company AI-model module or modify its existing model routing, `.env`, or native 1024-dimensional MXBai embedding behavior.

## Apply

Merge the files below at their matching relative paths. Treat the service file as a focused merge reference if the company branch has unrelated local edits.

Run focused verification from the company repository:

```bash
python -m pytest backend/tests/test_evidence_service.py -q
python -m compileall -q backend/app/services/evidence
```

Then rebuild only the affected application services without deleting volumes:

```bash
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
```

Do not use `-v`, delete volumes, reset the container runtime, or add provider-specific controls.

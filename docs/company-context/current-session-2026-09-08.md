# Context update — 2026-09-08

## Authority decision

The user supplied a current company `EvidenceService` candidate after the
memory-draft endpoint failed during import. That file was treated as the latest
live-code candidate for the affected service, ahead of the older company
snapshot and dated transfer archives.

The pasted file placed `_generate_draft_stage` and `_draft_repair_instruction`
outside `EvidenceService`, causing an `IndentationError` during backend import.
The corrected complete candidate compiles successfully. The local source and
`company_code/` snapshot now retain the compatible behavioral hardening:

- Require exactly one JSON object containing 5–12 factual notes, each under
  300 characters.
- Retry once with a stage-specific repair instruction rather than a generic
  JSON request.
- Return accurate retryable errors for unreadable, unavailable, and schema
  invalid responses.
- Request OpenAI-compatible JSON mode for evidence memory-draft notes and
  synthesis in the captured company `AITextClient`.

The actual company deployment has not been verified. On the company machine,
rebuild `backend`, recreate `backend` and `memory-worker`, then confirm logs
show `json_mode=True` for evidence memory-draft calls. If the gateway rejects
`response_format`, remove only the two memory-draft purposes from the JSON-mode
condition and retain the prompt and parser hardening.

## R5 evidence-classification overlay

The later successful-but-unreadable DeepSeek section-classification response
showed `finish_reason=stop`, 5,025 response characters, and `json_mode=False`.
That establishes a response-contract failure rather than token truncation. The
company R5 transfer consolidates the full R4 routing/RAG-v1 source set with the
missing evidence-review overlay and a provider-neutral classification change:
JSON-object mode, a 4,096-token per-batch cap, batches of eight sections,
exact section-ID/schema validation, and one repair retry. Its fallback leaves
the category blank and the confidence absent so manual review remains usable.

R5 is a source overlay, not proof of live deployment or gateway JSON-mode
support. Run its preflight against the live checkout before rebuilding backend,
memory-worker, and frontend. If the gateway rejects `response_format`, retain
all batching, validation, retry, and UI hardening; remove only the classification
purpose from the JSON-mode condition until the gateway is corrected.

## Evidence reuse and memory subject-system transfer R1

The mixed-DOCX reuse path must return the persisted `mixed` flag, section
proposals, and child sources. A company runtime traceback also established that
the repository needs `child_sources`; its absence is an `AttributeError`, not
an indentation problem.

For memory promotion, title and summary text are not trusted as graph-system
associations. The new R1 package makes subject systems visible in the promotion
UI, preselects source associations, permits an explicit reviewer selection when
needed, and sends those IDs to the promotion API. The service merges explicit
IDs with persisted source IDs and fails immediately with a clear validation
message if neither exists, instead of queueing a doomed long-term-memory job.

## September 9 multi-source promotion and TypeScript correction

For mixed DOCX evidence, child sources own the ingested chunks and confirmed
system associations; the parent source can legitimately have neither. R3 makes
all detected child sources selected by default for one category-aware memory
draft, while allowing reviewers to exclude unrelated sources. Promotion retains
every selected source reference and merges their confirmed subject IDs.

The company frontend type checker reported `unknown[]` at the child-source
`systemIds` boundary. R4 accepts only arrays of strings before updating React
`string[]` state; it does not cast malformed values or alter any API, provider,
volume, backend, or worker contract.

# Company shared-search recovery and agent guidance - October 20, 2026

## Subsequent evaluator transfer preparation

The user requested a ZIP for the document-only retrieval evaluator update.
Evidence-family R25 is the next additive revision after R24; available R1–R24
references were reviewed. The company candidate retains its stricter case
validator and provider-neutral retrieval-only factory while adding report v20,
answer-hit/rank metrics up to ten and operational diagnostics. Only five
evaluator production files are transferred; no app services, ranking changes,
provider configuration, Compose, migration, private data or tests are bundled.
50 focused tests pass, two private/live checks skip; tests remain in the company
snapshot. See the [R25 transfer guide](../../transfers/versions.md#company_evidence_rag_answer_hit_r25_2026-10-20).
This is not a live source refresh, deployment or measured company benchmark.
The runtime evidence below remains separate.

## Authority and current status

User-supplied company terminal output and a completed chat trace now establish
successful OpenSearch-backed document and active-memory retrieval for one
historical-knowledge question. This supersedes the retrieval uncertainty in the
[October 19 checkpoint](current-session-2026-10-19.md). It is not a new capture of
the live source tree or proof that every R24 file and worker setting was applied.

The terminal identifies `~/projects/cs-innovation`, OpenSearch 3.6.0 and Lucene
10.4.0. The container was up for 18 hours, recent logs showed routine maintenance,
and an authenticated HTTPS request with the host CA file succeeded. No passwords,
private incident content, document text, or session identifiers are retained here.

## Failure sequence and recovery

1. The original CA bind source and `/app/opensearch-root-ca.pem` were directories,
   causing `IsADirectoryError`. The client needs a regular PEM certificate file.
   The CA then worked; subsequent failures reached OpenSearch over HTTPS.
2. Index searches initially returned 404. The user later reported completing
   backfill. The full dry-run/apply outputs and matching Postgres/index counts
   were not supplied, so completion is a user report rather than a count audit.
3. Evidence search then returned HTTP 500. OpenSearch logs showed Lucene prefetch
   failing in `MappedMemoryUtils.isLoaded0` with `Operation not permitted` during
   search and segment merging. A simple count-style text search still returned
   HTTP 200 and five matches; that did not exercise every application query path.
4. The suggested workaround was `- node.store.allow_mmap=false` under the
   `opensearch` service's Compose environment, followed by recreation of that
   service with its named data volume retained. This uses ordinary file reads
   for the default index store. The effective node setting has not been captured,
   and the exact Coder/Podman/host permission restriction remains unproven.
5. A later backend trace showed connection refused followed by HTTP 503. These
   are consistent with temporary startup/unavailability, but their exact timing
   relative to recreation was not verified. Subsequent terminal and chat results
   demonstrate recovery for the observed request.

The single-node evidence index was yellow with an active primary and an
unassigned replica. That status alone did not explain the Lucene permission
failure. Fixing CA, runtime settings, or a temporary outage does not require
reingestion or backfill when the existing projections are intact. Backfill is
appropriate when projections were missed or a compatible index needs rebuilding.

## Successful application trace

- `searchKnowledge` ran with status `ok` and returned cited `evidence_chunk`
  results plus an `active` `long_term_memory` with evidence references.
- Shared diagnostics explicitly reported `documentBackend: opensearch` and
  `memoryBackend: opensearch`. Document diagnostics included lexical and semantic
  candidates, `searchBackend: opensearch`, and `rankingMethod: rrf`.
- There was no search exception or Postgres fallback in that trace. The answer
  verifier approved the response, and session events were persisted.

This confirms the shared retrieval path for that request. It does not establish
complete corpus coverage, scope/expiry isolation across cases, worker projection
health, or factual correctness of the final browser answer. A heading ranked
first while the memory supplied incident details; review direct passage support
and citations before treating verifier approval as answer-quality validation.
Use reviewed evidence cases and representative memory questions for wider checks.

## Company coding-agent guidance prepared locally

`company_code/AGENTS.md` was rewritten as a concise, self-contained guide intended
to become root `AGENTS.md` in the company checkout. It covers live-checkout
precedence, provider-neutral clients, storage ownership, shared search, summary
promotion, backfill boundaries, retained volumes/TLS, worker recreation and
verification. The local Windows root `AGENTS.md` was left unchanged.

The user asked to inspect the local changes before packaging. This session's
AGENTS edit did not create a ZIP or deploy the file. A separate handover/examples
R1 package is already recorded in the workspace's transfer index; its existence
does not establish user review or deployment of this draft. No new revision or
archive is created by this context refresh. The broader company source snapshot
still predates the live shared-search rollout.

## Remaining checks

- Capture active Postgres and both OpenSearch index counts; successful retrieval
  proves relevant records exist, not that the corpus is complete.
- Compare live R23/R24 source, Compose and all worker settings before copying
  historical overlays. Preserve any live memory-mapping workaround.
- Confirm the effective node setting and inspect search/merge errors if failures
  recur. A successful root endpoint alone is weaker than a real application search.
- Review the final answer against cited passages and rerun the reviewed RAG cases.

Operational commands and data-repair boundaries are maintained in the
[OpenSearch runbook](../../../docs/app/opensearch-trial.md#backfill-reingestion-and-postgres-repair).

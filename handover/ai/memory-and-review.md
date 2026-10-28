# Memory, review, and knowledge reuse

[Back to handbook](../README.md)

## Two different meanings of memory

**Session memory** keeps a conversation coherent: current goal, selected/resolved systems, filters, progress, recent tools and evidence. It belongs to the current session and helps follow-up questions such as "what about its upstream systems?"

**Long-term operational memory** retains reusable investigation summaries, resolution notes and failure patterns across sessions. It has a lifecycle, scope, provenance and review decision. It is not a full transcript store and should not be populated with unbounded raw telemetry.

## Session implementation

Postgres stores `agent_sessions`, `session_events`, and `session_state`. The browser retains the returned session ID and can replay history through `/api/ai/chat-sessions/{session_id}/history`. Session state is a compact working view; events preserve the history behind it.

`proposeSessionMemoryUpdate` adds a proposal to run context. The coordinator and write guard validate the proposal before merging it. The model cannot silently write arbitrary state. User preferences are separate from shared operational memory.

Relevant code starts at [memory coordinator](../../backend/app/services/memory/coordinator.py), [short-term memory package](../../backend/app/services/memory/short_term/__init__.py), and [session repository](../../backend/app/repositories/postgres_session_repository.py).

## Durable memory lifecycle

```text
Investigation or reviewed evidence
 -> advisory memory proposal / editable draft
 -> backend validation and explicit promotion where applicable
 -> pipeline job and review lifecycle
 -> eligible active memory
 -> Postgres/pgvector recall and optional OpenSearch projection
```

The exact entry path affects whether a job or review is needed, so inspect the service result/status instead of assuming every proposal instantly becomes active. A draft summary shown in the import UI is not a persisted searchable record. Explicit evidence promotion must retain selected references and confirmed system IDs.

The durable service lives at [memory/long_term/service.py](../../backend/app/services/memory/long_term/service.py); ingestion is under [memory/ingestion](../../backend/app/services/memory/ingestion/__init__.py). Postgres owns validity, review, expiry and attribution. OpenSearch's memory index is a projection, not the review authority.

## Scope and shared knowledge

`default-team` makes operational memory reusable across the workspace/team. `user_id` and `session_id` identify origin and continuity; they are not the visibility boundary for shared recall. Scope checks need to be paired with actual authorization before an enterprise/multi-team rollout. The current browser identity mechanism must not be described as company SSO.

Review endpoints list pending records, fetch details and approve/reject them. Use the deployed frontend/backend contract together: old frontend descriptions that imply memories are exclusively private to one anonymous user are incomplete for the shared-scope model.

## Recall and truth precedence

Use this order when sources disagree:

1. Current explicit user instructions.
2. Current graph and successful backend evidence.
3. Current session state and recent history.
4. Recalled long-term memory.
5. General model knowledge.

An active memory can support a specifically historical incident fact when its title, summary, details, timestamp or references directly support that fact. It cannot prove that a service is currently down, that an old fix is currently appropriate, or that the dependency graph still matches the historical incident.

The online recall verifier judges relevance. `expected` and `acceptable` can remain verified context; explicit `irrelevant` candidates are blocked; `unknown` or omitted judgments remain unverified advisory context. The final answer verifier still checks whether the claimed historical detail is actually present. Do not collapse "relevant," "reviewed," and "factually established now" into one confidence flag.

## Memory search paths

`recallLongTermMemory` remains Postgres/pgvector recall. R23's `searchKnowledge` can retrieve active memory chunks from `memory-chunks-v1` alongside original documents, with Postgres rechecks and a fallback path. These routes have different diagnostics and should be tested independently.

Newly eligible memory must be projected by the appropriate consumer. R24 adds missing memory-worker OpenSearch configuration and repairs a backfill import cycle. A memory may exist correctly in Postgres while shared OpenSearch search cannot find it; that is a projection problem, not evidence that the memory has disappeared.

## What to retain after an incident

R30 document refresh preserves memory records and does not rebuild their search
index or regenerate drafts. When changed chunks have persisted memory links,
promotion references or stored job proposals, refresh stops that source for
citation review. It must not replace chunk IDs behind existing historical claims
without an explicit reviewed reference migration. Exact unchanged chunk identities
can remain. Use separate memory backfill for missed `memory-chunks-v1` projection.

A useful `failure_pattern` includes stable system IDs, symptoms, bounded signals/time windows, dependency context, suspected versus confirmed cause, resolution when known, and original evidence references. Keep log lines in the selected log backend and metric samples in Prometheus when those integrations arrive. Memory should contain compact reviewed lessons and pointers.

Future learning means improved retrieval and reviewed thresholds/patterns first. It does not mean online model fine-tuning from every chat or telemetry record. Proposed post-incident curation and specialist workflows are described in the [future plan](../roadmap/future-platform.md).

Further detail: [current memory](../../docs/ai/current-memory.md), [memory pipeline](../../docs/database/memory-pipeline.md), [memory roadmap](../../docs/ai/memory-roadmap.md).

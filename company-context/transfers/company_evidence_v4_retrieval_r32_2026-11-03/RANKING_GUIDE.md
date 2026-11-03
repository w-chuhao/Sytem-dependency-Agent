# V4 retrieval ranking experiments

V4 is implemented locally as independently configurable experiments. Defaults
retain existing ranking: OpenSearch RRF, Postgres 0.6 semantic / 0.4 lexical,
no exact-match boost, and no reranker. Deployment and measured improvements
are separate from implementation. No re-ingestion or index migration is needed.

## Retrieval behavior

`EvidenceRetrievalService` builds a deterministic intent containing the original
normalized query, resolved system IDs, explicit source/metadata filters, and up
to 32 exact hints. Technical identifiers, dotted keys/versions, and double-quoted
or backtick-quoted component names become exact hints. Date/version strings in
the question are ranking hints; they never imply current approval or silently
activate deferred version/lifecycle filters. No model constructs search queries.

Both search backends retain scope, active-source, system/source, and optional
metadata filtering. OpenSearch candidates are hydrated from authoritative
Postgres rows before subsequent ranking. Structural/context-only filtering,
profile handling, deduplication, and the Postgres minimum-relevance gate remain
in place before boosts or model reranking.

`EVIDENCE_RANKING_METHOD=rrf` switches only the Postgres fallback to independent
semantic/lexical rank fusion, using `1 / (60 + rank)` per candidate list.
`legacy` restores its previous blend. OpenSearch continues using RRF regardless.

`EVIDENCE_EXACT_MATCH_BOOST_ENABLED=true` adds a bounded bonus for complete
identifiers found in passage bodies, excluding inherited heading prefixes.
The bonus is at most 25% of the highest eligible base score, multiplied by the
fraction of exact hints matched. For example, `E-123` matches `E-123.` but not
`E-1234`; `retry.timeout` does not match `retry.timeout.extra`. Matching hints
cannot revive a candidate rejected by the existing relevance/content gates.

## Optional reranker endpoint

No reranking dependency, model, or service is installed automatically. Configure
a backend-accessible scoring endpoint implementing this contract:

```json
{
  "query": "How do we resolve E-123?",
  "documents": ["Resolve E-123 by increasing the pool.", "Restart the gateway."],
  "top_n": 2,
  "model": "optional-model-name"
}
```

The response must score every supplied document exactly once:

```json
{"results": [{"index": 1, "relevance_score": 0.2}, {"index": 0, "relevance_score": 0.9}]}
```

Higher scores rank first. Indices map back to the original authorized passages;
the endpoint cannot substitute source text, IDs, or citations. A cross-encoder
service can implement this contract. The optional `model` key is omitted when
unset. API keys are sent as bearer tokens and require HTTPS; TLS verification
uses the standard system trust configuration.

```text
EVIDENCE_RERANKER_ENABLED=true
EVIDENCE_RERANKER_URL=https://your-internal-reranker/score
EVIDENCE_RERANKER_MODEL=your-model
EVIDENCE_RERANKER_CANDIDATE_LIMIT=40
EVIDENCE_RERANKER_MAX_CHARS=4000
EVIDENCE_RERANKER_TIMEOUT_SECONDS=3
```

The backend reranks only the best 20–40 validated, deduplicated candidates.
It requests enough candidates upstream to fill this budget where available;
filters can still leave fewer passages. The scoring query is capped at 2,000
characters, and each scoring passage at the configured character limit. Full
original text and precise citations are retained for returned results.
Failures, timeouts, incomplete/duplicate indices, and invalid scores preserve
the deterministic ranking and selected search backend. A successful empty
OpenSearch result remains empty.

## Benchmark and rollback

Reuse the existing evaluator documented in the target repository at backend/app/evaluation_test/evidence_rag/README.md
with the same reviewed cases, source corpus, embeddings, backend, and result
limit. Restart the backend or evaluator process after changing settings.
Compare these runs independently:

1. Baseline: `EVIDENCE_RANKING_METHOD=legacy`, boost disabled, reranker disabled.
2. Postgres RRF: change only the ranking method to `rrf`; OpenSearch already
   uses RRF, so this experiment matters only on the Postgres path.
3. Exact hints: enable the boost while keeping the reranker disabled.
4. Bounded reranking: enable a configured reranker only when expected answer
   passages appear among candidates but rank too low.

Use answer MRR, Answer Hit@K, coverage, reviewed precision, negative-case
inspection, backend/fallback counts, and search latency p50/p95. Do not promote
a configuration merely because unit tests pass. Private case files and reports
remain private; no measured corpus gains are asserted here.

Verbose JSON evaluation retains passage `retrievalDiagnostics`: intent,
ranking method/backend, base score, matched hints, bonus, reranker status,
reranker score, and reranker latency. `hybridScore` remains the deterministic
score including the bonus; after successful reranking, result order follows
`rerankerScore`. `scoreMarginToNext` uses that score within the reranked pool;
it is null at the boundary between scoring methods. Compact reports remain
unchanged.

Rollback: disable the boost and reranker, and set the Postgres method to
`legacy`. Existing scope, citation, parent-context, and tool contracts remain
unchanged. V5 conversational rewriting and evidence-sufficiency routing are
separate work.

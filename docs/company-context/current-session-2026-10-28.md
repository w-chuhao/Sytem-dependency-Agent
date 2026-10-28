# Neo4j graph-chat traversal hang — October 28, 2026

## Live evidence supplied by the user

A company graph-chat request remained at orchestration step 3 after the agent
selected `listAffectedSystems`. `SHOW TRANSACTIONS` showed an active Neo4j
transaction running the deployed query:

```cypher
MATCH (failed:System)-[r:AFFECTS*1..]->(affected:System)
WHERE toLower(failed.systemId) = toLower($id)
  AND (size(r) = 1 OR all(rel IN r WHERE coalesce(rel.propagate, true) = true))
RETURN DISTINCT affected.systemId AS systemId
ORDER BY systemId
```

The first captured transaction had run for 20 minutes 14 seconds. A direct
request to `/api/graph/affected/aps` timed out after 20 seconds with no HTTP
response. The user then terminated that transaction and received Neo4j's
`Transaction terminated.` response. A later `SHOW TRANSACTIONS` capture showed
another instance of the same query, transaction `neo4j-transaction-9`, still
running after 3 hours 39 minutes. The available output does not establish
which request started that second transaction or whether it was later stopped.

Separate, fast count queries reported 70 `System` nodes, 95 `AFFECTS`
relationships and six direct outgoing relationships from `aps`. These results
locate the observed wait in the Neo4j affected-systems query. Cycles and many
alternative paths are plausible because `*1..` enumerates paths without a hop
bound; the supplied results do not prove which topology caused the high cost.
`DISTINCT` removes duplicate results after matching and does not itself bound
path exploration. No live root-cause query failure was reported, although its
snapshot query used the same unbounded pattern.

## Prepared company change

The locally prepared [graph reachability R1 transfer](../../output/transfers/company_graph_reachability_r1_2026-10-28/README.md)
contains three production files: a new traversal helper, an updated Neo4j
repository and the query module with two retired path queries removed. The
helper reads `AFFECTS` edges once, then visits reachable nodes using breadth-first
traversal. It preserves the old rules: a direct neighbor is returned
even when its edge has `propagate=false`; every edge on a longer path must
propagate; missing propagation defaults to true. Root causes retain minimum
positive hop counts. Cycles, parallel edges, duplicate legacy IDs, non-System
intermediate nodes and case-insensitive root matching are covered in local tests.

The Neo4j edge read has a 15-second server query timeout, operation metadata
and start/completion/failure timing in backend logs. A 100,000-edge budget
raises an error rather than returning a partial result. The read covers the
whole `AFFECTS` graph, including unrelated components; this is acceptable for
the observed 95-edge graph but would need a scoped design for a much larger
topology. The database timeout does not cover connection waits or later AI
model calls.

The focused offline suite passed 25 tests, including 1,600 comparisons with
the original path semantics on generated graphs and a dense 70-node graph.
Package hashes, ZIP contents, file list and preflight passed locally. These
tests use database result doubles; live Cypher execution and response time on
the company host are still unverified.

## Authority and next checks

The live company checkout and running image were not inspected or changed in
this session. The user's logs establish the old query was deployed at the time
of capture; they do not establish the current checkout contents or that R1 has
been installed. `company_code/` contains a targeted local candidate, not a
fresh copy of that live checkout. The R1 ZIP is a transport artifact, not a
deployment. Keep the existing company data volumes and private configuration.

Before rollout, compare the three `FILES_TO_COPY.txt` paths with the actual
company checkout and merge any newer edits; use the transfer README's preflight
and file-first staging procedure. Confirm and cancel only still-running old
affected/root-cause transactions before retrying. After copying the files,
rebuild the shared backend image and recreate backend, memory-worker and
evidence-worker separately as described in the transfer README. Verify the
running image contains the new helper, then time `/api/graph/affected/aps`,
`/api/graph/root-causes/aps` and the original chat request. Check backend
`[GRAPH]` timing logs and `SHOW TRANSACTIONS` for any remaining old query.
Record the company results before marking the fix deployed or resolved.

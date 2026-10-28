# Company graph reachability R1

Prepared October 28, 2026. New independent family; no earlier graph-reachability
revisions incorporated or required. Narrow overlay, not a cumulative company
application. Requires the existing company Neo4jGraphRepository/service/tool
contracts and neo4j Python driver >=5.20,<6. It preserves the existing company
AI, evidence, Docling, database and frontend baseline. No deployment performed.

## Problem and behavior

The supplied live output shows listAffectedSystems enumerating unbounded
AFFECTS paths for over three hours on a graph with 70 systems and 95 edges.
The direct affected endpoint also times out. Cycles/path multiplicity are a
leading explanation, not proven by the supplied counts alone.

Affected systems and root causes now read the edges once and use breadth-first
reachability. Work is O(V+E) for the snapshot and traversal, not proportional to
the number of paths. No hop limit or APOC installation is required.

Preserved rules: direct neighbors count even when propagate=false; every edge
on a longer path must permit propagation. Missing/null propagate means true.
Root causes retain minimum positive hop counts and ordering. Positive-length
cycles can return the starting system, as before. System IDs retain their case;
root matching remains case-insensitive in Cypher. Internal node identity avoids
merging legacy duplicate IDs. Non-System intermediate nodes remain traversable.

The Neo4j edge query has a 15-second server transaction timeout and operation
metadata. This is not a 15-second end-to-end HTTP deadline: connection acquisition,
network delays and later model calls have separate timing. Start/completion/failure
messages and elapsed time are flushed to backend logs. Exceptions propagate through
the existing tool error handling; they do not become successful empty results.

The snapshot reads all AFFECTS edges, including disconnected components. A
100,000-edge safety limit is checked with one extra row; exceeding it raises an
error instead of silently truncating results. This approach suits the reported
small topology. A larger graph should use a scoped/frontier traversal design.

## Exact production files

- backend/app/repositories/graph_reachability.py (new)
- backend/app/repositories/neo4j_graph_repository.py (delegates two methods)
- backend/app/repositories/graph_queries.py (removes two retired path queries)

FILES_TO_COPY.txt lists only these production paths. README.md, preflight.py,
BASELINE.txt and SHA256SUMS.txt stay in staging. Tests are available locally in
company_code/backend/tests, outside this transfer. No settings, secrets, schemas,
volumes, model assignments or dependencies are included.

## Stage, compare and copy

The ZIP only transports this folder. Extract outside the live checkout. Use the
actual checkout path if it differs from the example:

```sh
TRANSFER_DIR="$HOME/transfer-staging/company_graph_reachability_r1_2026-10-28"
TARGET_REPO="$HOME/projects/cs-innovation"
python3 "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"

while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Preflight checks package checksums, LF-normalized source baseline hashes and
company provider boundaries. It makes no database/model calls and does not read
private env files. A baseline mismatch means newer/different live source: merge
manually rather than overwriting it. Specifically, import DependencyReachability,
remove the two old query imports, delegate list_affected_systems/list_root_causes,
and remove their retired constants after checking other live imports. Preserve
all other live methods and queries. The helper is a new file. Strict checksum
checks after manual merging can differ legitimately; review and smoke-test that
merged source rather than forcing it to match an older whole file.

Only after preflight passes and comparison confirms there are no newer/conflicting
live edits, back up and copy the three paths:

```sh
BACKUP_DIR="$HOME/transfer-backups/graph-reachability-r1-$(date +%Y%m%d-%H%M%S)"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
  fi
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python3 "$TRANSFER_DIR/preflight.py" "$TARGET_REPO" --installed
```

Before rebuilding, cancel only confirmed old runaway affected/root-cause
transactions in Neo4j. Capture their IDs/query text first. Existing transactions
are not repaired by copying new source. Do not repeat the slow endpoint on the
old backend.

## Rebuild and verify

From the target checkout, rebuild the shared image and recreate its consumers
separately for the company Podman Compose wrapper:

```sh
cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker

docker compose exec backend python -c 'from app.repositories.graph_reachability import QUERY_TIMEOUT_SECONDS; print(QUERY_TIMEOUT_SECONDS)'
curl --max-time 25 -sS -w '\nHTTP %{http_code}, elapsed %{time_total}s\n' 'http://127.0.0.1:8000/api/graph/affected/aps'
curl --max-time 25 -sS -w '\nHTTP %{http_code}, elapsed %{time_total}s\n' 'http://127.0.0.1:8000/api/graph/root-causes/aps'
docker compose logs --since=5m --tail=100 backend
```

Look for [GRAPH] start/completion lines with counts/duration, successful structured
API responses, and then retry the original chat question. Check SHOW TRANSACTIONS
for any remaining old variable-length query. Curl timeouts alone do not cancel
server work. No Neo4j/Postgres restart or data deletion is required.

## Validation and limits

25 focused tests pass locally: repository mapping, graph service contracts,
cycles/self-loops, direct nonpropagating edges, null propagation, alternate routes,
parallel edges, missing roots, legacy IDs, lazy-read failures and edge-budget failure.
A brute-force implementation of the original relationship-unique path semantics
matches traversal on 200 generated graphs, all four roots and both directions
(1,600 comparisons). A complete directed graph of 70 nodes/4,830 edges completes
with one edge read. These are offline Python tests with database result doubles;
live Cypher execution, company image rebuild, deployment and response timing still
require the smoke checks above.

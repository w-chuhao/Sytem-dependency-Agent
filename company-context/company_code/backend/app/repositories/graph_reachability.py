"""Cycle-safe dependency reachability without enumerating Neo4j paths."""

from collections import defaultdict, deque
from collections.abc import Callable
import time
from typing import Any

from neo4j import Query


QUERY_TIMEOUT_SECONDS = 15.0
MAX_SNAPSHOT_EDGES = 100_000

# Internal element IDs keep distinct nodes separate, even for legacy duplicate
# system IDs. Non-System intermediate nodes are allowed by the original query.
DEPENDENCY_EDGES_QUERY = """
  MATCH (source)-[r:AFFECTS]->(target)
  RETURN elementId(source) AS sourceKey,
         source:System AS sourceIsSystem,
         source.systemId AS sourceSystemId,
         coalesce(source:System AND toLower(source.systemId) = toLower($id), false) AS sourceIsRoot,
         elementId(target) AS targetKey,
         target:System AS targetIsSystem,
         target.systemId AS targetSystemId,
         coalesce(target:System AND toLower(target.systemId) = toLower($id), false) AS targetIsRoot,
         coalesce(r.propagate, true) = true AS propagate
  LIMIT $edgeLimit
"""


class DependencyReachability:
    """Read a bounded edge snapshot and visit each reachable node once.

    One-hop neighbors count regardless of propagate. Longer paths must consist
    entirely of propagating edges. A returned one-hop neighbor must therefore
    not be marked visited until reached through propagating edges as well.
    """

    def __init__(self, session_factory: Callable[[], Any]):
        self._session_factory = session_factory

    def affected_systems(self, system_id: str) -> list[str]:
        return [row["systemId"] for row in self._traverse(system_id, upstream=False)]

    def root_causes(self, system_id: str) -> list[dict[str, Any]]:
        return sorted(
            self._traverse(system_id, upstream=True),
            key=lambda row: (row["minHops"], self._system_sort_key(row["systemId"])),
        )

    @staticmethod
    def _system_sort_key(system_id: Any) -> tuple[bool, str]:
        # Cypher sorts missing IDs last. Preserve them rather than invent IDs.
        return system_id is None, system_id or ""

    def _traverse(self, system_id: str, *, upstream: bool) -> list[dict[str, Any]]:
        operation = "listRootCauses" if upstream else "listAffectedSystems"
        started_at = time.perf_counter()
        print(f"[GRAPH] {operation} started", flush=True)
        try:
            rows = self._load_edges(system_id, operation)
            result = self._reachable_systems(rows, upstream=upstream)
        except Exception:
            print(f"[GRAPH] {operation} failed after {time.perf_counter() - started_at:.3f}s", flush=True)
            raise
        print(
            f"[GRAPH] {operation} completed in {time.perf_counter() - started_at:.3f}s "
            f"(edges={len(rows)}, systems={len(result)})",
            flush=True,
        )
        return result

    def _load_edges(self, system_id: str, operation: str) -> list[Any]:
        query = Query(
            DEPENDENCY_EDGES_QUERY,
            timeout=QUERY_TIMEOUT_SECONDS,
            metadata={"operation": operation},
        )
        with self._session_factory() as session:
            result = session.run(query, {"id": system_id, "edgeLimit": MAX_SNAPSHOT_EDGES + 1})
            rows = list(getattr(result, "records", result))
        if len(rows) > MAX_SNAPSHOT_EDGES:
            raise RuntimeError(
                f"Dependency graph exceeds the {MAX_SNAPSHOT_EDGES}-edge traversal safety limit; "
                "no partial impact result was returned."
            )
        return rows

    def _reachable_systems(self, rows: list[Any], *, upstream: bool) -> list[dict[str, Any]]:
        adjacency: dict[str, list[tuple[str, bool]]] = defaultdict(list)
        systems: dict[str, Any] = {}
        roots: set[str] = set()
        for row in rows:
            for prefix in ("source", "target"):
                key = row[prefix + "Key"]
                if row[prefix + "IsSystem"]:
                    systems[key] = row[prefix + "SystemId"]
                if row[prefix + "IsRoot"]:
                    roots.add(key)
            start, end = row["sourceKey"], row["targetKey"]
            if upstream:
                start, end = end, start
            adjacency[start].append((end, row["propagate"] is True))

        # Zero-hop roots are expansion seeds, not results. Positive-length
        # cycles back to a root still count, matching the original Cypher.
        distances = dict.fromkeys(roots, 0)
        pending = deque(roots)
        reached: dict[str, int] = {}
        for root in roots:
            for neighbor, _propagate in adjacency[root]:
                reached[neighbor] = 1

        while pending:
            current = pending.popleft()
            next_hops = distances[current] + 1
            for neighbor, propagate in adjacency[current]:
                if not propagate:
                    continue
                reached[neighbor] = min(reached.get(neighbor, next_hops), next_hops)
                if neighbor not in distances:
                    distances[neighbor] = next_hops
                    pending.append(neighbor)

        # Distinct nodes can share an ID in legacy data. Match DISTINCT and
        # root-cause grouping by returning the minimum positive hop count per ID.
        by_system: dict[Any, int] = {}
        for node, hops in reached.items():
            if node in systems:
                name = systems[node]
                by_system[name] = min(by_system.get(name, hops), hops)
        return [
            {"systemId": name, "minHops": by_system[name]}
            for name in sorted(by_system, key=self._system_sort_key)
        ]

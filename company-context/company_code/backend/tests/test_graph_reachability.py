"""Compare cycle-safe traversal with the old relationship-unique path rules."""

import random

import pytest

from backend.app.repositories import graph_reachability as reachability
from backend.app.repositories.graph_reachability import DependencyReachability


def edge(source, target, propagate=True, *, root="a"):
    return {
        "sourceKey": source, "sourceIsSystem": True, "sourceSystemId": source,
        "sourceIsRoot": source.lower() == root.lower(),
        "targetKey": target, "targetIsSystem": True, "targetSystemId": target,
        "targetIsRoot": target.lower() == root.lower(),
        # This is the Cypher expression's output, including coalesce(null, true).
        "propagate": propagate is not False,
    }


class Session:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.closed = True

    def run(self, query, params):
        self.calls.append((query, params))
        return iter(self.rows)


def run(rows, *, upstream=False):
    session = Session(rows)
    traversal = DependencyReachability(lambda: session)
    result = traversal.root_causes("a") if upstream else traversal.affected_systems("a")
    assert session.closed
    assert len(session.calls) == 1
    query, params = session.calls[0]
    assert query.timeout == 15.0
    assert query.metadata["operation"] == ("listRootCauses" if upstream else "listAffectedSystems")
    assert params == {"id": "a", "edgeLimit": reachability.MAX_SNAPSHOT_EDGES + 1}
    return result


def test_cycle_and_self_loop_keep_positive_length_return_to_root():
    assert run([edge("a", "b"), edge("b", "c"), edge("c", "a")]) == ["a", "b", "c"]
    assert run([edge("a", "a", False)]) == ["a"]
    assert run([edge("a", "b"), edge("b", "c"), edge("c", "a")], upstream=True) == [
        {"systemId": "c", "minHops": 1},
        {"systemId": "b", "minHops": 2},
        {"systemId": "a", "minHops": 3},
    ]


def test_nonpropagating_direct_result_does_not_block_later_valid_route():
    rows = [edge("a", "b", False), edge("a", "c", None), edge("c", "b"), edge("b", "d")]
    assert run(rows) == ["b", "c", "d"]


@pytest.mark.parametrize("upstream", [False, True])
def test_nonpropagating_edge_is_only_allowed_on_a_one_hop_path(upstream):
    pairs = [("a", "b", False), ("b", "c", True), ("a", "d", True), ("d", "e", False)]
    rows = [edge(target, source, value) if upstream else edge(source, target, value)
            for source, target, value in pairs]
    result = run(rows, upstream=upstream)
    assert result == ([{"systemId": "b", "minHops": 1}, {"systemId": "d", "minHops": 1}]
                      if upstream else ["b", "d"])


def test_parallel_relationships_and_multiple_paths_are_deduplicated():
    assert run([edge("a", "b", False), edge("a", "b"), edge("a", "c"),
                edge("b", "d"), edge("c", "d")]) == ["b", "c", "d"]


def test_missing_root_or_isolated_root_returns_empty():
    assert run([]) == []
    assert run([edge("b", "c")]) == []
    assert run([edge("b", "c")], upstream=True) == []


def test_non_system_intermediates_are_traversed_but_not_returned():
    rows = [edge("a", "middle"), edge("middle", "b")]
    rows[0]["targetIsSystem"] = False
    rows[1]["sourceIsSystem"] = False
    assert run(rows) == ["b"]


def test_internal_node_identity_is_not_merged_by_duplicate_system_ids():
    rows = [edge("a", "b1"), edge("b2", "c")]
    rows[0]["targetSystemId"] = "b"
    rows[1]["sourceSystemId"] = "b"
    assert run(rows) == ["b"]


def test_legacy_null_system_id_is_sorted_last():
    rows = [edge("a", "b"), edge("a", "missing")]
    rows[1]["targetSystemId"] = None
    assert run(rows) == ["b", None]


def test_snapshot_limit_fails_instead_of_returning_partial_impact(monkeypatch):
    monkeypatch.setattr(reachability, "MAX_SNAPSHOT_EDGES", 2)
    session = Session([edge("a", "b"), edge("b", "c"), edge("c", "d")])
    with pytest.raises(RuntimeError, match="no partial impact"):
        DependencyReachability(lambda: session).affected_systems("a")
    assert session.closed


def test_exception_during_lazy_result_consumption_is_propagated():
    def failing_rows():
        yield edge("a", "b")
        raise TimeoutError("database timeout")

    session = Session(failing_rows())
    with pytest.raises(TimeoutError, match="database timeout"):
        DependencyReachability(lambda: session).affected_systems("a")
    assert session.closed


def old_path_results(rows, root, upstream):
    """Exhaustive oracle: no repeated relationship, one-hop exception, positive paths."""
    adjacency = {}
    for index, row in enumerate(rows):
        source, target = row["sourceKey"], row["targetKey"]
        if upstream:
            source, target = target, source
        adjacency.setdefault(source, []).append((index, target, row["propagate"]))
    found = {}

    def visit(node, used, propagates):
        for index, target, enabled in adjacency.get(node, []):
            if index in used:
                continue
            hops = len(used) + 1
            allowed = propagates and enabled
            if hops == 1 or allowed:
                found[target] = min(found.get(target, hops), hops)
            if allowed:
                visit(target, used | {index}, allowed)

    visit(root, set(), True)
    return found


def test_random_cyclic_graphs_match_original_path_semantics():
    rng = random.Random(20261028)
    traversal = DependencyReachability(lambda: None)
    for _ in range(200):
        pairs = [(rng.choice("abcd"), rng.choice("abcd"), rng.choice([True, False, None]))
                 for _ in range(rng.randrange(1, 9))]
        for root in "abcd":
            rows = [edge(source, target, enabled, root=root) for source, target, enabled in pairs]
            for upstream in (False, True):
                actual = traversal._reachable_systems(rows, upstream=upstream)
                assert {row["systemId"]: row["minHops"] for row in actual} == old_path_results(rows, root, upstream)


def test_dense_graph_uses_one_edge_read_and_finishes_without_path_enumeration():
    nodes = ["a"] + [f"n{index}" for index in range(69)]
    rows = [edge(source, target) for source in nodes for target in nodes if source != target]
    assert run(rows) == sorted(nodes)

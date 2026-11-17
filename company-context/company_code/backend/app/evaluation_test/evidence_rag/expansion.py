"""Bounded production context reads, scored separately from ranked retrieval."""

from time import perf_counter
from typing import Any

from .diagnostics import answer_coverage, phrase_coverage


def validate_policy(anchors: int, window: int) -> None:
    if type(anchors) is not int or not 0 <= anchors <= 10:
        raise ValueError("Context anchors must be an integer between 0 and 10.")
    if type(window) is not int or not 0 <= window <= 2:
        raise ValueError("Context window must be an integer between 0 and 2.")


def expand_context(
    rows: list[dict[str, Any]], spans: list[str], *, scope_id: str,
    service: Any, anchors: int, window: int,
) -> dict[str, Any]:
    """Read distinct initial anchors only; parent prose never earns citation credit."""
    validate_policy(anchors, window)
    passages = {}
    for index, row in enumerate(rows):
        key = (row.get("sourceId"), row.get("chunkId"))
        # Production rows have stable IDs; preserve malformed baseline text without
        # treating anonymous test/custom rows as the same passage.
        key = key if all(key) else ("anonymous", index)
        passages.setdefault(key, str(row.get("text") or ""))
    baseline = phrase_coverage(list(passages.values()), spans)
    result = {"status": "disabled" if not anchors else "completed", "window": window,
              "anchorLimit": anchors, "steps": [], "errorCount": 0, "latencyMs": 0.0,
              "initialCoverage": baseline["score"], "firstCompleteExpansionStep": None}
    seen = set()
    for rank, anchor in enumerate(rows if anchors else [], 1):
        key = (anchor.get("sourceId"), anchor.get("chunkId"))
        if key in seen:
            continue
        seen.add(key)
        step = {"step": len(result["steps"]) + 1, "anchorRank": rank,
                "sourceId": key[0], "anchorChunkId": key[1], "window": window,
                "status": "completed", "results": [], "parent": None}
        started = perf_counter()
        try:
            if not all(key):
                raise ValueError("Context anchor requires sourceId and chunkId.")
            response = service.get_context(chunk_id=key[1], scope_id=scope_id, window=window)
            children = response["results"]
            if not isinstance(children, list) or any(not isinstance(child, dict) for child in children):
                raise ValueError("Context results must be a list of passages.")
            # Validate the complete response before awarding any coverage.
            for child in children:
                if child.get("sourceId") != key[0] or not child.get("chunkId") or not child.get("citation"):
                    raise ValueError("Expanded children require same-source identities and citations.")
            parent = response.get("parent")
            if parent is not None and not isinstance(parent, dict):
                raise ValueError("Context parent must be an object or null.")
            step["parent"] = ({**parent, **answer_coverage(str(parent.get("text") or ""), spans)}
                              if parent else None)
            for child in children:
                child_key = (child["sourceId"], child["chunkId"])
                step["results"].append({**child, "duplicate": child_key in passages,
                                        **answer_coverage(str(child.get("text") or ""), spans)})
                passages.setdefault(child_key, str(child.get("text") or ""))
            step["truncated"] = bool(response.get("truncated"))
        except Exception as error:
            step.update(status="error", error=str(error) or type(error).__name__)
            result["errorCount"] += 1
        step["latencyMs"] = round((perf_counter() - started) * 1000, 3)
        result["latencyMs"] += step["latencyMs"]
        coverage = phrase_coverage(list(passages.values()), spans)
        step["cumulativeCoverage"] = coverage
        parent_matches = (step.get("parent") or {}).get("matchedAnswerSpans", [])
        step["parentOnlyAnswerSpans"] = [span for span in parent_matches if span not in coverage["matchedAnswerSpans"]]
        if baseline["score"] != 1 and coverage["score"] == 1 and result["firstCompleteExpansionStep"] is None:
            result["firstCompleteExpansionStep"] = step["step"]
        result["steps"].append(step)
        if len(result["steps"]) >= anchors:
            break
    final = phrase_coverage(list(passages.values()), spans)
    result.update(expandedCoverage=final["score"], expandedHit=final["score"] == 1,
                  coverageGain=round(final["score"] - baseline["score"], 4),
                  missingAnswerSpans=final["missingAnswerSpans"],
                  latencyMs=round(result["latencyMs"], 3))
    if result["errorCount"]:
        result["status"] = "partial"
    return result


def summarize_expansion(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Partial runs retain diagnostics but cannot enter expanded-quality averages."""
    expansions = [row["contextExpansion"] for row in results if "contextExpansion" in row]
    scored = [row for row in expansions if row["status"] == "completed"]

    def mean(field):
        return round(sum(row[field] for row in scored) / len(scored), 4) if scored else None

    return {"scoredCaseCount": len(scored),
            "unscoredCaseCount": len(results) - len(scored),
            "completedSteps": sum(step["status"] == "completed" for row in expansions for step in row["steps"]),
            "executionErrorCount": sum(row["errorCount"] for row in expansions),
            "expandedCoverage": mean("expandedCoverage"), "expandedHitRate": mean("expandedHit"),
            "coverageGain": mean("coverageGain"),
            "latencyMs": round(sum(row["latencyMs"] for row in expansions), 3)}


def compact_expansion(expansion: dict[str, Any]) -> dict[str, Any]:
    return {key: expansion[key] for key in ("status", "expandedCoverage", "expandedHit",
            "coverageGain", "firstCompleteExpansionStep", "errorCount")}


def format_expansion(expansion: dict[str, Any]) -> list[str]:
    lines = [f"  Context expansion: {expansion['status']}; coverage={expansion['expandedCoverage']}; "
             f"gain={expansion['coverageGain']}; errors={expansion['errorCount']}"]
    for step in expansion.get("steps", []):
        lines.append(f"    Expansion {step['step']}: anchor rank {step['anchorRank']}, "
                     f"chunk={step['anchorChunkId']}, status={step['status']}, ms={step['latencyMs']}")
        if step["status"] == "error":
            lines.append(f"      Error: {step['error']}")
        for child in step["results"]:
            lines.append(f"      Child {child['chunkId']}: {child['citation']}; "
                         f"truncated={child.get('textTruncated', False)}; missing={child['missingAnswerSpans']}")
            lines.append(f"        Text: {child.get('text') or ''}")
        if step.get("parent"):
            lines.append(f"      Parent (diagnostic only): {step['parent'].get('text') or ''}")
        lines.append(f"      Cumulative coverage: {step['cumulativeCoverage']['score']}; "
                     f"parent-only phrases: {step['parentOnlyAnswerSpans']}")
    return lines

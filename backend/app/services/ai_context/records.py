"""Normalize existing evidence into canonical records without changing source data."""

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from typing import Any

from .rendering import serialize
from .selection import TEXT_FIELDS


def fingerprint(value: Any) -> str:
    return sha256(serialize(value).encode("utf-8")).hexdigest()


def source_ids(value: Any) -> list[str]:
    """Only stable identifiers enter diagnostics; never copy source prose or queries."""
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {"sourceId", "chunkId", "memoryId", "systemId", "id", "resolvedSystemId", "from", "to", "target"} and isinstance(item, (str, int)):
                found.append(f"{key}:{item}")
            elif key in {"systemIds", "dependencyPathSystemIds"} and isinstance(item, list):
                found.extend(f"systemId:{identifier}" for identifier in item if isinstance(identifier, str))
            elif isinstance(item, (dict, list)):
                found.extend(source_ids(item))
    elif isinstance(value, list):
        for item in value:
            found.extend(source_ids(item))
    return list(dict.fromkeys(found))


@dataclass
class ContextRecord:
    id: str
    section: str
    value: Any
    order: int


def normalize(context: dict) -> list[ContextRecord]:
    """Prefer full records; audit entries link to evidence instead of repeating it."""
    records: list[ContextRecord] = []
    seen: dict[str, ContextRecord] = {}
    fingerprints: dict[tuple[str, str], str] = {}

    def add(section, value, identity=None):
        value = deepcopy(value)
        if isinstance(value, dict):
            identity = next((f"{key}:{value[key]}" for key in ("chunkId", "memoryId") if value.get(key)), identity)
        identity = identity or f"{section}:{fingerprint(value)}"
        if identity in seen:
            existing = seen[identity]
            if isinstance(value, dict) and isinstance(existing.value, dict) and identity.startswith("chunkId:"):
                # Neighbor expansion can return a fuller version of an already seen passage.
                merged = {**existing.value, **{key: item for key, item in value.items() if item is not None}}
                for key in TEXT_FIELDS:
                    old, new = existing.value.get(key), value.get(key)
                    if isinstance(old, str) and isinstance(new, str) and len(old) > len(new):
                        merged[key] = old
                existing.value = merged
            return identity
        content_key = (section, fingerprint(value))
        if content_key in fingerprints:
            return fingerprints[content_key]
        record = ContextRecord(identity, section, value, len(records))
        records.append(record)
        seen[identity] = record
        fingerprints[content_key] = identity
        return identity

    # Full memory records take precedence over copies carried by search summaries.
    for item in context.get("memoryReferences") or []:
        add("historical_memory", item)

    graph_data = context.get("graphData")

    def evidence(value, identity):
        if isinstance(value, dict) and isinstance(value.get("results"), list):
            metadata = {key: item for key, item in value.items() if key != "results"}
            ids = [add("current_evidence", metadata, identity + ":coverage")]
            for item in value["results"]:
                section = "historical_memory" if isinstance(item, dict) and (item.get("memoryId") or item.get("type") == "long_term_memory") else "current_evidence"
                ids.append(add(section, item))
            return ids
        else:
            return [add("current_evidence", value, identity)]

    graph_ids = []
    if graph_data is not None:
        if isinstance(graph_data, list) and graph_data and all(
            isinstance(item, dict) and (item.get("memoryId") or item.get("type") == "long_term_memory") for item in graph_data
        ):
            graph_ids = [add("historical_memory", item) for item in graph_data]
        else:
            graph_ids = evidence(graph_data, "graphData")

    successful_steps = set()
    for index, trace in enumerate(context.get("toolTrace") or []):
        if not isinstance(trace, dict):
            continue
        step = f"tool:{trace.get('step', index + 1)}:{trace.get('tool', '')}"
        status = trace.get("status", "ok")
        audit = {key: value for key, value in trace.items() if key not in {"result", "summary"}}
        if status == "ok":
            successful_steps.add((trace.get("step"), trace.get("tool")))
            tool = trace.get("tool")
            if tool == "describeDataCapabilities":
                audit["capabilitiesNotEvidence"] = trace.get("result")
            elif tool == "recallLongTermMemory":
                if not context.get("memoryReferences"):
                    recalled = trace.get("result") or []
                    if isinstance(recalled, dict):
                        recalled = recalled.get("sample") or []
                    for item in recalled:
                        if isinstance(item, dict):
                            add("historical_memory", item)
                audit["evidenceRefs"] = [record.id for record in records if record.section == "historical_memory"]
            elif tool not in {"proposeLongTermMemory", "proposeSessionMemoryUpdate"} and "result" in trace:
                value = trace["result"]
                if graph_data is not None and is_graph_copy(value, graph_data):
                    audit["evidenceRefs"] = graph_ids
                else:
                    audit["evidenceRefs"] = evidence(value, step)
            add("audit", audit, step + ":audit")
        else:
            add("tool_failures", audit, step + ":failure")

    for index, item in enumerate(context.get("evidence") or []):
        if not isinstance(item, dict) or (item.get("step"), item.get("tool")) in successful_steps:
            continue
        identity = f"tool:{item.get('step', index + 1)}:{item.get('tool', '')}"
        if item.get("tool") in {"proposeLongTermMemory", "proposeSessionMemoryUpdate", "describeDataCapabilities", "recallLongTermMemory"}:
            # Legacy evidence-only callers must not promote memory/proposals to current facts.
            add("audit", {"tool": item.get("tool"), "status": item.get("status"), "notCurrentEvidence": True}, identity + ":audit")
            continue
        if item.get("status") == "ok":
            evidence(item.get("summary", item), identity)
        else:
            add("tool_failures", item, identity + ":failure")

    # Reference-only records retain provenance but are never passage evidence.
    for ref in context.get("references") or []:
        if not isinstance(ref, dict):
            continue
        identity = next((f"{key}:{ref[key]}" for key in ("chunkId", "memoryId") if ref.get(key)), None)
        if identity and identity in seen:
            if isinstance(seen[identity].value, dict):
                seen[identity].value = {**ref, **seen[identity].value}
            continue
        add("audit", {"referenceOnly": True, **ref})

    history_text = set()
    for turn in context.get("history") or []:
        if not isinstance(turn, dict):
            continue
        turn = {key: value for key, value in turn.items() if key in {"role", "message", "content", "answer", "intent", "params"}}
        if turn.get("message") == turn.get("answer"):
            turn.pop("answer", None)
        history_text.update(str(turn[key]) for key in ("message", "content", "answer") if turn.get(key))
        add("conversation", turn)
    state = context.get("sessionState") or {}
    for key in ("selectedSystems", "resolvedSystems", "lastResultSet", "currentGoal", "temporaryFilters", "taskProgress", "sessionPreferences", "pendingClarification", "visitedSystemIds", "recentContext"):
        if key in state and state[key] is not None:
            value = state[key]
            if key == "recentContext" and isinstance(value, list):
                value = [item for item in value if str(item) not in history_text]
            add("session_hints", {key: value}, f"session:{key}")
    for key in ("intent", "plan", "incidentFrame", "retrievalContext", "answerDraft", "evidenceRequest", "evidenceSufficiency", "fallbackContext"):
        if context.get(key):
            add("session_hints", {key: context[key]}, f"control:{key}")
    return records


def is_graph_copy(value: Any, graph: Any) -> bool:
    if value == graph:
        return True
    if not isinstance(value, dict):
        return False
    if isinstance(graph, list):
        return value.get("kind") == "array" and value.get("count") == len(graph) and value.get("sample") == graph[:len(value.get("sample") or [])]
    if isinstance(graph, dict):
        if value.get("kind") == "graph":
            return value.get("nodeCount") == len(graph.get("nodes") or []) and value.get("nodeSample") == (graph.get("nodes") or [])[:10] and value.get("edgeSample") == (graph.get("edges") or [])[:10]
        if "sampleRows" in value and "rows" in graph:
            return value["sampleRows"] == graph["rows"][:10] and value.get("rowCount") == graph.get("rowCount", len(graph["rows"]))
    return False

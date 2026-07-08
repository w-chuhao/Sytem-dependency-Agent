"""Service-layer logic for short term memory."""

import re
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

from ..memory import DEFAULT_SESSION_STATE


RECENT_CONTEXT_LIMIT = 6
LAST_TOOL_RESULTS_LIMIT = 5
VISITED_SYSTEM_LIMIT = 20
SELECTED_SYSTEM_LIMIT = 10
LAST_RESULT_SET_LIMIT = 200


@dataclass
class ShortTermMemoryUpdate:
    """Encapsulates short term memory update behavior."""
    state: dict[str, Any]
    useful_context: list[str] = field(default_factory=list)


# Builds deterministic session-scoped working memory from structured backend facts.
class ShortTermMemoryBuilder:
    """Encapsulates short term memory builder behavior."""
    _SMALL_TALK = {
        "can you hear me",
        "good afternoon",
        "good evening",
        "good morning",
        "hello",
        "hey",
        "hi",
        "how are you",
        "k",
        "no",
        "nope",
        "ping",
        "thanks",
        "thank you",
        "test",
        "testing",
        "ok",
        "okay",
        "haha",
        "nice",
        "cool",
        "great",
        "sure",
        "whats up",
        "yes",
        "yep",
        "yo",
    }
    _SECRET_PATTERNS = [
        re.compile(r"(?i)\b(api[_ -]?key|token|password|secret|credential)\s*[:=]\s*\S+"),
        re.compile(r"(?i)\b(postgresql|postgres|neo4j|mysql|mongodb)://\S+"),
        re.compile(r"(?i)\bsk-[A-Za-z0-9_-]+"),
    ]

    def build(
        self,
        current_state: dict[str, Any],
        question: str,
        response: dict[str, Any],
        memory_proposals: list[dict[str, Any]] | None = None,
    ) -> ShortTermMemoryUpdate:
        """Perform build."""
        sanitized_question = self._sanitize_text(question)
        state = self._merge_state(current_state)
        useful_context: list[str] = []
        proposals = memory_proposals or []

        if self._is_small_talk(sanitized_question) and not self._has_non_memory_tool_trace(response) and not proposals:
            state["pendingClarification"] = None
            return ShortTermMemoryUpdate(state=state)

        self._apply_memory_proposals(state, proposals, useful_context)
        self._update_from_response(state, response, useful_context)

        if useful_context:
            state["recentContext"] = self._append_capped(
                state.get("recentContext") or [],
                useful_context,
                RECENT_CONTEXT_LIMIT,
            )

        return ShortTermMemoryUpdate(state=state, useful_context=useful_context)

    # Converts structured memory notes into compact prompt history rows.
    def history_from_state(self, state: dict[str, Any]) -> list[dict[str, Any]]:
        """Perform history from state."""
        context = state.get("recentContext") if isinstance(state, dict) else []
        if not isinstance(context, list):
            return []
        return [
            {
                "role": "user",
                "message": str(item),
                "answer": "",
                "intent": "sessionMemory",
                "params": {},
            }
            for item in context
            if str(item).strip()
        ][-RECENT_CONTEXT_LIMIT:]

    def _merge_state(self, state: dict[str, Any]) -> dict[str, Any]:
        """Internal helper for merge state."""
        merged = deepcopy(DEFAULT_SESSION_STATE)
        if not isinstance(state, dict):
            return merged
        for key, value in state.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = {**merged[key], **value}
            elif key in merged:
                merged[key] = value
        return merged

    def _update_from_response(
        self,
        state: dict[str, Any],
        response: dict[str, Any],
        useful_context: list[str],
    ) -> None:
        """Internal helper for update from response."""
        state["pendingClarification"] = response.get("answer") if response.get("status") == "needs_clarification" else None
        state["references"] = response.get("references") or state.get("references") or []
        state["evidence"] = response.get("evidence") or state.get("evidence") or []

        visited_system_ids = list(dict.fromkeys(state.get("visitedSystemIds") or []))
        selected_systems = list(dict.fromkeys(state.get("selectedSystems") or []))
        resolved_systems = dict(state.get("resolvedSystems") or {})
        last_tool_results = []
        completed_steps = []

        for trace_item in response.get("toolTrace") or []:
            if not isinstance(trace_item, dict):
                continue
            tool_name = str(trace_item.get("tool") or "").strip()
            args = trace_item.get("args") if isinstance(trace_item.get("args"), dict) else {}
            system_id = str(args.get("systemId") or "").strip()
            if system_id:
                visited_system_ids.append(system_id)
                selected_systems.append(system_id)
                useful_context.append(f"Selected system: {system_id}.")

            result = trace_item.get("result")
            if isinstance(result, dict) and result.get("resolvedSystemId"):
                raw_system_id = str(args.get("rawSystemId") or result["resolvedSystemId"])
                resolved_systems[raw_system_id] = result["resolvedSystemId"]

            if tool_name:
                completed_steps.append(tool_name)
            last_tool_results.append(
                {
                    "tool": tool_name,
                    "status": trace_item.get("status"),
                    "result": result,
                }
            )

        state["visitedSystemIds"] = list(dict.fromkeys(visited_system_ids))[-VISITED_SYSTEM_LIMIT:]
        state["selectedSystems"] = list(dict.fromkeys(selected_systems))[-SELECTED_SYSTEM_LIMIT:]
        state["resolvedSystems"] = resolved_systems
        state["lastToolResults"] = last_tool_results[-LAST_TOOL_RESULTS_LIMIT:]
        self._update_last_result_set(state, response, useful_context)
        state["taskProgress"] = {
            **(state.get("taskProgress") or {}),
            "currentStep": completed_steps[-1] if completed_steps else state.get("taskProgress", {}).get("currentStep"),
            "completedSteps": completed_steps[-LAST_TOOL_RESULTS_LIMIT:],
            "nextStep": "summarize impact" if completed_steps else state.get("taskProgress", {}).get("nextStep"),
        }

    def _apply_memory_proposals(
        self,
        state: dict[str, Any],
        proposals: list[dict[str, Any]],
        useful_context: list[str],
    ) -> None:
        """Internal helper for apply memory proposals."""
        filters = dict(state.get("temporaryFilters") or {})
        preferences = dict(state.get("sessionPreferences") or {})

        for proposal in proposals:
            memory_type = proposal.get("memoryType")
            entities = proposal.get("entities") if isinstance(proposal.get("entities"), dict) else {}
            if memory_type == "session_goal" and proposal.get("text"):
                goal = str(proposal["text"]).strip()
                state["currentGoal"] = goal
                useful_context.append(f"Current goal: {goal.rstrip('.')}.")
            elif memory_type == "temporary_filter":
                filters.update(entities)
                for key, value in entities.items():
                    useful_context.append(f"Temporary filter: {key}={value}.")
            elif memory_type == "session_preference":
                preferences.update(entities)
                for key, value in entities.items():
                    useful_context.append(f"Session preference: {key}={value}.")
            elif memory_type == "clarification" and proposal.get("text"):
                state["pendingClarification"] = str(proposal["text"])

        state["temporaryFilters"] = filters
        state["sessionPreferences"] = preferences

    def _update_last_result_set(
        self,
        state: dict[str, Any],
        response: dict[str, Any],
        useful_context: list[str],
    ) -> None:
        """Internal helper for update last result set."""
        source_tool = self._last_primary_tool(response.get("toolTrace") or [])
        system_ids = self._extract_system_ids(response.get("data"))
        if not system_ids:
            for trace_item in reversed(response.get("toolTrace") or []):
                if not isinstance(trace_item, dict):
                    continue
                system_ids = self._extract_system_ids(trace_item.get("result"))
                if system_ids:
                    source_tool = str(trace_item.get("tool") or source_tool or "").strip() or None
                    break

        system_ids = list(dict.fromkeys(system_ids))[:LAST_RESULT_SET_LIMIT]
        if not system_ids:
            return

        state["lastResultSet"] = {
            "sourceTool": source_tool,
            "resultType": "systems",
            "systemIds": system_ids,
            "count": len(system_ids),
            "createdFromQuestion": state.get("currentGoal"),
        }
        useful_context.append(
            f"Previous result set: {len(system_ids)} systems"
            f"{f' from {source_tool}' if source_tool else ''}."
        )

    def _last_primary_tool(self, tool_trace: list[Any]) -> str | None:
        """Internal helper for last primary tool."""
        for trace_item in reversed(tool_trace):
            if not isinstance(trace_item, dict):
                continue
            tool_name = str(trace_item.get("tool") or "").strip()
            if tool_name:
                return tool_name
        return None

    def _extract_system_ids(self, value: Any) -> list[str]:
        """Internal helper for extract system ids."""
        if isinstance(value, list):
            if all(isinstance(item, str) for item in value):
                return [item.strip() for item in value if item.strip()]
            ids = []
            for item in value:
                ids.extend(self._extract_system_ids(item))
            return ids

        if not isinstance(value, dict):
            return []

        if isinstance(value.get("systemIds"), list):
            return [str(item).strip() for item in value["systemIds"] if str(item).strip()]

        if isinstance(value.get("nodes"), list):
            ids = []
            for node in value["nodes"]:
                if not isinstance(node, dict):
                    continue
                ids.append(str(node.get("id") or node.get("systemId") or "").strip())
            return [system_id for system_id in ids if system_id]

        if isinstance(value.get("groups"), list):
            ids = []
            for group in value["groups"]:
                if isinstance(group, dict):
                    ids.extend(str(item).strip() for item in group.get("systems", []) if str(item).strip())
            return ids

        if value.get("systemId"):
            return [str(value["systemId"]).strip()]

        return []

    def _has_non_memory_tool_trace(self, response: dict[str, Any]) -> bool:
        """Internal helper for has non memory tool trace."""
        for trace_item in response.get("toolTrace") or []:
            if not isinstance(trace_item, dict):
                continue
            if trace_item.get("tool") != "proposeSessionMemoryUpdate":
                return True
        return False

    def _append_capped(self, existing: list[Any], additions: list[str], limit: int) -> list[str]:
        """Internal helper for append capped."""
        values = [str(item).strip() for item in existing if str(item).strip()]
        values.extend(str(item).strip() for item in additions if str(item).strip())
        return list(dict.fromkeys(values))[-limit:]

    def _sanitize_text(self, text: str) -> str:
        """Internal helper for sanitize text."""
        sanitized = str(text or "").strip()
        for pattern in self._SECRET_PATTERNS:
            sanitized = pattern.sub(lambda match: f"{match.group(1) if match.groups() else 'secret'}=<redacted>", sanitized)
        return sanitized

    def _is_small_talk(self, text: str) -> bool:
        """Internal helper for is small talk."""
        normalized = re.sub(r"[^a-z0-9 ]+", "", text.lower()).strip()
        normalized = " ".join(normalized.split())
        if self._has_memory_signal(normalized):
            return False
        if len(normalized.split()) <= 2 and "?" not in normalized:
            return True
        return normalized in self._SMALL_TALK

    def _has_memory_signal(self, normalized: str) -> bool:
        """Internal helper for has memory signal."""
        return any(
            term in normalized
            for term in [
                "affected",
                "affects",
                "blast radius",
                "cypher",
                "dependencies",
                "dependency",
                "depends",
                "detailed",
                "downstream",
                "external",
                "impact",
                "include cypher",
                "internal",
                "plain english",
                "propagate",
                "protocol",
                "root cause",
                "root-cause",
                "short answer",
                "system",
                "upstream",
            ]
        )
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
    state: dict[str, Any]
    useful_context: list[str] = field(default_factory=list)


# Builds deterministic session-scoped working memory from structured backend facts.
class ShortTermMemoryBuilder:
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
        sanitized_question = self._sanitize_text(question)
        state = self._merge_state(current_state)
        useful_context: list[str] = []
        proposals = memory_proposals or []

        if self._is_small_talk(sanitized_question) and not self._has_non_memory_tool_trace(response) and not proposals:
            state["pendingClarification"] = None
            return ShortTermMemoryUpdate(state=state)

        proposed_goal = self._proposal_text(proposals, "session_goal")
        if proposed_goal:
            state["currentGoal"] = proposed_goal
            useful_context.append(f"Current goal: {proposed_goal.rstrip('.')}.")
        elif self._should_store_raw_goal(sanitized_question, response):
            state["currentGoal"] = sanitized_question or state.get("currentGoal")

        self._update_filters_and_preferences(state, sanitized_question, useful_context)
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
        merged = deepcopy(DEFAULT_SESSION_STATE)
        if not isinstance(state, dict):
            return merged
        for key, value in state.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = {**merged[key], **value}
            elif key in merged:
                merged[key] = value
        return merged

    def _update_filters_and_preferences(
        self,
        state: dict[str, Any],
        question: str,
        useful_context: list[str],
    ) -> None:
        normalized = question.lower()
        filters = dict(state.get("temporaryFilters") or {})
        preferences = dict(state.get("sessionPreferences") or {})

        propagate = self._extract_propagate(normalized)
        if propagate is not None:
            filters["propagate"] = propagate
            useful_context.append(f"Temporary filter: propagate={str(propagate).lower()}.")

        system_type = self._extract_system_type(normalized)
        if system_type:
            filters["systemType"] = system_type
            useful_context.append(f"Temporary filter: systemType={system_type}.")

        direction = self._extract_direction(normalized)
        if direction:
            filters["direction"] = direction
            filters["relationship"] = filters.get("relationship") or "AFFECTS"
            useful_context.append(f"Query direction: {direction}.")

        max_depth = self._extract_max_depth(normalized)
        if max_depth is not None:
            filters["maxDepth"] = max_depth
            useful_context.append(f"Temporary filter: maxDepth={max_depth}.")

        if any(phrase in normalized for phrase in ["simple terms", "less technical", "plain english"]):
            preferences["answerStyle"] = "simple"
            useful_context.append("Session answer style: simple.")
        if "short answer" in normalized or "keep it short" in normalized or "keep answers short" in normalized:
            preferences["detailLevel"] = "short"
            useful_context.append("Session detail level: short.")
        if "detailed" in normalized or "more detail" in normalized:
            preferences["detailLevel"] = "detailed"
            useful_context.append("Session detail level: detailed.")
        if "include cypher" in normalized or "show cypher" in normalized:
            preferences["includeCypher"] = True
            useful_context.append("Session preference: include Cypher when relevant.")

        state["temporaryFilters"] = filters
        state["sessionPreferences"] = preferences

    def _update_from_response(
        self,
        state: dict[str, Any],
        response: dict[str, Any],
        useful_context: list[str],
    ) -> None:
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
                self._apply_tool_memory(tool_name, state, useful_context)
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

    def _apply_tool_memory(self, tool_name: str, state: dict[str, Any], useful_context: list[str]) -> None:
        filters = dict(state.get("temporaryFilters") or {})
        if tool_name in {"listAffectedSystems", "getDownstreamGraph"}:
            filters["direction"] = "downstream"
            filters["relationship"] = "AFFECTS"
            useful_context.append("Task context: downstream impact analysis.")
        elif tool_name == "listRootCauses":
            filters["direction"] = "upstream"
            filters["relationship"] = "AFFECTS"
            useful_context.append("Task context: upstream root-cause analysis.")
        state["temporaryFilters"] = filters

    def _apply_memory_proposals(
        self,
        state: dict[str, Any],
        proposals: list[dict[str, Any]],
        useful_context: list[str],
    ) -> None:
        filters = dict(state.get("temporaryFilters") or {})
        preferences = dict(state.get("sessionPreferences") or {})

        for proposal in proposals:
            memory_type = proposal.get("memoryType")
            entities = proposal.get("entities") if isinstance(proposal.get("entities"), dict) else {}
            if memory_type == "temporary_filter":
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
        for trace_item in reversed(tool_trace):
            if not isinstance(trace_item, dict):
                continue
            tool_name = str(trace_item.get("tool") or "").strip()
            if tool_name:
                return tool_name
        return None

    def _extract_system_ids(self, value: Any) -> list[str]:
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

    def _proposal_text(self, proposals: list[dict[str, Any]], memory_type: str) -> str:
        for proposal in proposals:
            if proposal.get("memoryType") == memory_type:
                return str(proposal.get("text") or "").strip()
        return ""

    def _should_store_raw_goal(self, question: str, response: dict[str, Any]) -> bool:
        normalized = re.sub(r"[^a-z0-9 ]+", " ", question.lower()).strip()
        normalized = " ".join(normalized.split())
        return self._has_memory_signal(normalized) or self._has_non_memory_tool_trace(response)

    def _has_non_memory_tool_trace(self, response: dict[str, Any]) -> bool:
        for trace_item in response.get("toolTrace") or []:
            if not isinstance(trace_item, dict):
                continue
            if trace_item.get("tool") != "proposeSessionMemoryUpdate":
                return True
        return False

    def _extract_propagate(self, normalized: str) -> bool | None:
        if re.search(r"\bpropagate\s*[=:]\s*true\b|\bpropagate true\b", normalized):
            return True
        if re.search(r"\bpropagate\s*[=:]\s*false\b|\bpropagate false\b", normalized):
            return False
        return None

    def _extract_system_type(self, normalized: str) -> str | None:
        if re.search(r"\binternal\b", normalized):
            return "Internal"
        if re.search(r"\bexternal\b", normalized):
            return "External"
        return None

    def _extract_direction(self, normalized: str) -> str | None:
        if any(term in normalized for term in ["downstream", "affected", "impact", "blast radius"]):
            return "downstream"
        if any(term in normalized for term in ["upstream", "root cause", "root-cause", "dependency source"]):
            return "upstream"
        return None

    def _extract_max_depth(self, normalized: str) -> int | None:
        match = re.search(r"\b(?:depth|max depth|up to)\s*(?:=|:)?\s*(\d+)\b", normalized)
        if not match:
            return None
        return max(1, min(10, int(match.group(1))))

    def _append_capped(self, existing: list[Any], additions: list[str], limit: int) -> list[str]:
        values = [str(item).strip() for item in existing if str(item).strip()]
        values.extend(str(item).strip() for item in additions if str(item).strip())
        return list(dict.fromkeys(values))[-limit:]

    def _sanitize_text(self, text: str) -> str:
        sanitized = str(text or "").strip()
        for pattern in self._SECRET_PATTERNS:
            sanitized = pattern.sub(lambda match: f"{match.group(1) if match.groups() else 'secret'}=<redacted>", sanitized)
        return sanitized

    def _is_small_talk(self, text: str) -> bool:
        normalized = re.sub(r"[^a-z0-9 ]+", "", text.lower()).strip()
        normalized = " ".join(normalized.split())
        if self._has_memory_signal(normalized):
            return False
        if len(normalized.split()) <= 2 and "?" not in normalized:
            return True
        return normalized in self._SMALL_TALK

    def _has_memory_signal(self, normalized: str) -> bool:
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

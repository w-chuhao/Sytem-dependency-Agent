## Provider-neutral merge reference

Merge the following hunks into the same paths in the company checkout. Keep
its existing `AITextClient` imports and do not copy any Gemini-specific code.

```diff
diff --git a/backend/app/services/graph_chat/intent_routing.py b/backend/app/services/graph_chat/intent_routing.py
--- a/backend/app/services/graph_chat/intent_routing.py
+++ b/backend/app/services/graph_chat/intent_routing.py
@@
     GRAPH_TERMS = (
@@
         "inventory",
     )
+
+    EVIDENCE_TERMS = (
+        "action item", "action items", "maintenance", "mitigation",
+        "mitigations", "recommendation", "recommendations", "report",
+        "runbook", "procedure",
+    )
@@
     def has_graph_intent(self, question: str) -> bool:
@@
         return any(term in normalized for term in self.GRAPH_TERMS)
+
+    def has_evidence_intent(self, question: str) -> bool:
+        """Return True when the user asks for operational-document knowledge."""
+        normalized = str(question or "").lower().strip()
+        return bool(normalized and self._has_any_term(normalized, self.EVIDENCE_TERMS))
diff --git a/backend/app/services/graph_chat/chat_service/routing.py b/backend/app/services/graph_chat/chat_service/routing.py
--- a/backend/app/services/graph_chat/chat_service/routing.py
+++ b/backend/app/services/graph_chat/chat_service/routing.py
@@
     if memory_override:
         return memory_override
+
+    if routing_policy.has_evidence_intent(question):
+        return {
+            **route_decision,
+            "route": "graph_query",
+            "confidence": max(route_confidence(route_decision), 1),
+            "reason": append_route_reason(
+                route_decision,
+                "Backend override: matched deterministic operational-evidence intent.",
+            ),
+            "possibleGraphIntent": "operational_evidence",
+        }
 
     if routing_policy.has_graph_intent(question):
diff --git a/backend/app/services/ai_agent/run_context.py b/backend/app/services/ai_agent/run_context.py
--- a/backend/app/services/ai_agent/run_context.py
+++ b/backend/app/services/ai_agent/run_context.py
@@
     evidence: list[dict[str, Any]] = field(default_factory=list)
     references: list[dict[str, Any]] = field(default_factory=list)
+    evidence_system_ids: list[str] = field(default_factory=list)
     last_tool_data: Any = None
diff --git a/backend/app/services/ai_agent/constants.py b/backend/app/services/ai_agent/constants.py
--- a/backend/app/services/ai_agent/constants.py
+++ b/backend/app/services/ai_agent/constants.py
@@
 - If a fact is not available in tool results, say it is not available in the current backend data.
+- Use searchUploadedEvidence for uploaded reports and cite returned citation labels when they affect the answer.
+- When evidence and graph tools both return results, present cited report actions separately from dependency context.
 - If a system name is approximate, call resolveSystemReference first when that tool is available.
diff --git a/backend/app/services/ai_agent/tools/evidence_search.py b/backend/app/services/ai_agent/tools/evidence_search.py
--- a/backend/app/services/ai_agent/tools/evidence_search.py
+++ b/backend/app/services/ai_agent/tools/evidence_search.py
@@
             results = EvidenceService().search(
                 query=query,
                 scope_id=str(run_context.session_state.get("scopeId") or "default-team"),
                 system_ids=systemIds or [], source_id=sourceId, limit=limit,
             )
+            run_context.evidence_system_ids = list(dict.fromkeys(
+                str(system_id).strip()
+                for item in results if isinstance(item, dict)
+                for system_id in item.get("systemIds") or []
+                if str(system_id).strip()
+            ))[:3]
             run_context.references.extend(
diff --git a/backend/app/services/ai_agent/langgraph_workflow/nodes.py b/backend/app/services/ai_agent/langgraph_workflow/nodes.py
--- a/backend/app/services/ai_agent/langgraph_workflow/nodes.py
+++ b/backend/app/services/ai_agent/langgraph_workflow/nodes.py
@@
         if parsed.get("type") == "final_answer":
+            required_action = self._required_evidence_search_action()
+            if required_action:
+                return {**state, "stepCount": step, "nextAction": required_action, "status": "tool_call"}
+            required_action = self._required_evidence_graph_context_action()
+            if required_action:
+                return {**state, "stepCount": step, "nextAction": required_action, "status": "tool_call"}
             required_action = self._required_long_term_memory_recall_action()
@@
+    def _required_evidence_search_action(self) -> dict[str, Any] | None:
+        context = get_current_run_context()
+        if context is None or "searchUploadedEvidence" not in self.tool_map:
+            return None
+        if any(item.get("tool") == "searchUploadedEvidence" for item in context.tool_trace if isinstance(item, dict)):
+            return None
+        return {"type": "tool_call", "tool": "searchUploadedEvidence", "args": {"query": context.question, "limit": 5}, "reason": "Backend-required evidence search before finalizing an investigation answer."}
+
+    def _required_evidence_graph_context_action(self) -> dict[str, Any] | None:
+        context = get_current_run_context()
+        if context is None:
+            return None
+        system_id = next((str(item).strip() for item in context.evidence_system_ids if str(item).strip()), "")
+        if not system_id:
+            return None
+        trace = [item for item in context.tool_trace if isinstance(item, dict) and item.get("status") == "ok"]
+        if not any(item.get("tool") == "resolveSystemReference" and item.get("args", {}).get("rawSystemId") == system_id for item in trace):
+            return {"type": "tool_call", "tool": "resolveSystemReference", "args": {"rawSystemId": system_id}, "reason": "Ground a confirmed evidence-associated system before adding graph context."}
+        if not any(item.get("tool") == "getSystemById" and item.get("args", {}).get("systemId") == system_id for item in trace):
+            return {"type": "tool_call", "tool": "getSystemById", "args": {"systemId": system_id}, "reason": "Add read-only graph context for the confirmed evidence-associated system."}
+        return None
```

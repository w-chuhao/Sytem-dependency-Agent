import json
import re
from typing import Any

from ..core.config import get_settings
from .ai_model_service import GeminiTextClient


# Extracts the first JSON object from model output text.
def extract_json(text: str) -> Any:
    trimmed = str(text or "").strip()
    fenced = re.search(r"```json\s*([\s\S]*?)```", trimmed, re.IGNORECASE)
    candidate = fenced.group(1) if fenced else trimmed
    return json.loads(candidate)


# Detects graph-chat questions that appear to request writes or destructive actions.
class DestructiveGraphRequestPolicy:
    # Returns the first destructive-operation warning found in a question.
    def detect(self, question: str) -> dict[str, Any] | None:
        normalized = str(question or "").lower()
        asks_for_delete = re.search(r"\b(delete|remove|drop|detach|erase)\b", normalized)
        graph_target = re.search(
            r"\b(node|nodes|system|systems|edge|edges|relationship|relationships|dependency|dependencies)\b",
            normalized,
        )
        if not asks_for_delete or not graph_target:
            return None
        return {
            "operation": "delete",
            "target": graph_target.group(1),
            "policy": "Delete operations are disabled in the chatbot. The chatbot may inspect the graph and explain supported workflows, but it cannot delete nodes, edges, relationships, dependencies, or systems.",
            "alternatives": [
                "Use the graph query tools to inspect the node first.",
                "Use CSV import only for controlled dependency upserts.",
                "Ask which systems, edges, or dependencies reference the item before making manual database changes.",
            ],
        }


# Creates compact summaries of graph tool results for prompts and responses.
class GraphToolResultSummarizer:
    # Summarizes a tool result according to intent-specific response needs.
    def summarize(self, result: Any) -> Any:
        if result is None:
            return None
        if isinstance(result, list):
            return {"kind": "array", "count": len(result), "sample": result[:5]}
        if isinstance(result, dict):
            if result.get("status") and isinstance(result.get("candidates"), list):
                return {
                    "status": result.get("status"),
                    "resolvedSystemId": result.get("resolvedSystemId"),
                    "candidates": result["candidates"][:5],
                }
            if isinstance(result.get("nodes"), list) and isinstance(result.get("edges"), list):
                return {
                    "kind": "graph",
                    "nodeCount": len(result["nodes"]),
                    "edgeCount": len(result["edges"]),
                    "nodeSample": result["nodes"][:5],
                    "edgeSample": result["edges"][:5],
                }
            if isinstance(result.get("rows"), list):
                return {
                    "columns": result.get("columns", []),
                    "rowCount": result.get("rowCount", len(result["rows"])),
                    "sampleRows": result["rows"][:5],
                }
            return result
        return result


# Builds bounded prompts for product fallback answers.
class GraphChatPromptBuilder:
    # Converts recent conversation turns into compact prompt context.
    def serialize_history(self, history: list[dict[str, Any]]) -> str:
        if not history:
            return "[]"
        return json.dumps(
            [
                {
                    "role": turn.get("role"),
                    "message": turn.get("message"),
                    "answer": turn.get("answer"),
                    "intent": turn.get("intent"),
                    "params": turn.get("params"),
                }
                for turn in history
            ]
        )

    # Builds a non-tool prompt for product or capability questions.
    def build_product_fallback_prompt(
        self,
        question: str,
        history: list[dict[str, Any]],
        context: dict[str, Any],
    ) -> str:
        return "\n".join(
            [
                "You are the chatbot for a system dependency viewer project.",
                "Answer the user's request conversationally and directly.",
                "Do not claim you changed the database.",
                "Do not generate Cypher.",
                "If the backend could not safely run a query, say that plainly without inventing graph facts.",
                "If asked on what can you do, describe the graph query and explanation tools, describe that you can import through a csv file, and say you cannot make manual database changes.",
                "Keep the answer concise and useful.",
                "",
                f"Recent conversation: {self.serialize_history(history)}",
                f"Current user question: {question}",
                f"Backend decision: {context.get('reason')}",
                f"Product policy: {context.get('policy')}",
                f"Safe alternatives: {json.dumps(context.get('alternatives') or [])}",
                "",
                "Return plain text only.",
            ]
        )


# Verifies model-written graph answers against the structured tool result.
class GraphAnswerVerifier:
    # Initializes the object with its dependencies and local state.
    def __init__(self, model_client: GeminiTextClient | None = None, model: str | None = None):
        settings = get_settings()
        self.model = model or settings.gemini_verifier_model
        self.model_client = model_client or GeminiTextClient(model=self.model)

    # Asks the verifier model to approve, revise, or mark an answer unverified.
    def verify(self, input_data: dict[str, Any]) -> dict[str, Any]:
        try:
            text = self.model_client.generate_text(
                self._build_prompt(input_data),
                "graph answer verification",
            )
            verification = self._normalize_verification(extract_json(text), input_data.get("answer", ""))
            self._log_outcome(verification)
            return verification
        except Exception as error:
            verification = {
                "status": "unverified",
                "model": self.model,
                "issues": [str(error) or "Verifier failed."],
                "correctedAnswer": "",
                "confidence": 0,
                "originalAnswerChanged": False,
            }
            self._log_outcome(verification)
            return verification

    # Applies verifier feedback to the graph-chat result payload.
    def apply_to_result(self, agent_result: dict[str, Any], verification: dict[str, Any]) -> dict[str, Any]:
        if verification.get("status") == "revised" and verification.get("correctedAnswer"):
            return {**agent_result, "answer": verification["correctedAnswer"], "verification": verification}
        return {**agent_result, "verification": verification}

    # Builds the verifier prompt from question, answer, and tool result data.
    def _build_prompt(self, input_data: dict[str, Any]) -> str:
        return "\n".join(
            [
                "You are a verifier for a read-only Neo4j dependency graph chatbot.",
                "Check whether the draft answer is fully grounded in the provided tool trace and graph data.",
                "The tool trace and graph data are the only source of graph truth.",
                "Flag invented systems, protocols, causes, severity, owners, operational status, or business impact.",
                "Preserve useful wording when it is grounded.",
                "If the draft is grounded, approve it.",
                "If unsupported claims exist, revise the answer so every claim is supported by the provided data.",
                "If you cannot verify because the inputs are malformed or insufficient, return unverified.",
                "Return JSON only in this exact shape:",
                '{ "status": "approved|revised|unverified", "issues": ["..."], "correctedAnswer": "...", "confidence": 0.0 }',
                "",
                f"Question: {input_data.get('question')}",
                f"Draft answer: {input_data.get('answer')}",
                f"AI explanation: {input_data.get('aiExplanation') or ''}",
                f"Tool trace: {json.dumps(input_data.get('toolTrace') or [])}",
                f"Graph data: {json.dumps(input_data.get('graphData'))}",
            ]
        )

    # Normalizes verifier model output into a stable verification object.
    def _normalize_verification(self, parsed: Any, fallback_answer: str) -> dict[str, Any]:
        status = parsed.get("status") if isinstance(parsed, dict) else None
        if status not in {"approved", "revised", "unverified"}:
            status = "unverified"

        corrected_answer = str(parsed.get("correctedAnswer") or "").strip() if isinstance(parsed, dict) else ""
        if status == "revised" and not corrected_answer:
            status = "unverified"

        issues = parsed.get("issues") if isinstance(parsed, dict) else []
        normalized_issues = [str(issue).strip() for issue in issues if str(issue).strip()] if isinstance(issues, list) else []
        try:
            confidence = float(parsed.get("confidence", 0)) if isinstance(parsed, dict) else 0
        except (TypeError, ValueError):
            confidence = 0

        return {
            "status": status,
            "model": self.model,
            "issues": normalized_issues[:5],
            "correctedAnswer": corrected_answer,
            "confidence": max(0, min(1, confidence)),
            "originalAnswerChanged": bool(status == "revised" and corrected_answer and corrected_answer != fallback_answer),
        }

    # Logs verifier status for operational visibility.
    def _log_outcome(self, verification: dict[str, Any]) -> None:
        print(
            "[Verifier] "
            f"status={verification.get('status')} "
            f"model={verification.get('model')} "
            f"issues={len(verification.get('issues') or [])} "
            f"changed={verification.get('originalAnswerChanged')} "
            f"confidence={verification.get('confidence')}"
        )

"""Read-only R5 integrity, compatibility, and routing checks; standard library only."""
from __future__ import annotations

import ast
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = [
    "backend/app/services/ai_agent/constants.py",
    "backend/app/services/shared/constants.py",
    "backend/app/services/graph_chat/chat_service/routing.py",
    "backend/app/services/graph_chat/intent_routing.py",
    "frontend/src/components/chat/ChatPanel.tsx",
    "frontend/src/components/chat/ChatResultData.tsx",
    "frontend/src/components/chat/ChatToolExplanation.tsx",
    "frontend/src/styles/chat.css"
]
SUPPORT = ["README.md", "FILES_TO_COPY.txt", "preflight.py"]
BANNED = ("GeminiTextClient", "GeminiEmbeddingClient", "GEMINI_", "google-genai", "langchain-google-genai")


def require(condition, message):
    if not condition:
        raise SystemExit("PRECHECK FAILED: " + message)


def text(path):
    return path.read_text(encoding="utf-8")


def check_routing(source):
    """Exercise route ownership and fallback without importing app dependencies."""
    tree = ast.parse(source)
    selected = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "apply_route_safety_overrides"
    ]
    namespace = {
        "Any": object,
        "MODEL_ROUTE_CONFIDENCE_THRESHOLD": 0.7,
        "memory_route_override": lambda *args: None,
        "route_confidence": lambda decision: float(decision.get("confidence", 0)),
        "looks_like_resolution_update": lambda question: False,
        "current_session_system_ids": lambda state: [],
        "append_route_reason": lambda decision, reason: reason,
    }
    exec(compile(ast.Module(body=selected, type_ignores=[]), "<routing>", "exec"), namespace)
    class Policy:
        def has_evidence_intent(self, question):
            return "report" in question
        def has_graph_intent(self, question):
            return "systems" in question
        def has_generic_intent(self, question):
            return False
        def has_read_only_information_request(self, question):
            return question.endswith("?")
    route = namespace["apply_route_safety_overrides"]
    for chosen in ("generic_chat", "needs_clarification", "unsupported", "graph_query"):
        decision = {"route": chosen, "confidence": 0.9}
        require(route(Policy(), "systems report", decision, {}) == decision,
                "confident model route was overridden")
    require(route(Policy(), "systems", {"route": "generic_chat", "confidence": 0.1}, {})["route"] == "graph_query",
            "low-confidence graph fallback missing")
    knowledge = route(Policy(), "What is the policy?", {"route": "unsupported", "confidence": 0.1}, {})
    require(knowledge.get("evidenceFirst") is True, "knowledge fallback missing")


def main():
    expected = set(FILES + SUPPORT + ["MANIFEST.sha256"])
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()}
    require(actual == expected, "unexpected or missing package paths: " + str(actual ^ expected))
    require(text(ROOT / "FILES_TO_COPY.txt").splitlines() == FILES, "copy list mismatch")
    manifest = {}
    for line in text(ROOT / "MANIFEST.sha256").splitlines():
        digest, path = line.split("  ", 1)
        manifest[path] = digest
    require(set(manifest) == expected - {"MANIFEST.sha256"}, "manifest path mismatch")
    for path, digest in manifest.items():
        require(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, "hash mismatch: " + path)
    for path in FILES:
        body = text(ROOT / path)
        require(not any(token in body for token in BANNED), "prohibited provider reference: " + path)
        if path.endswith(".py"):
            compile(body, path, "exec")
    check_routing(text(ROOT / FILES[2]))
    policy = text(ROOT / FILES[3])
    require("MAX_ATTEMPTS = 4" in policy and "routingRetryReasons" in policy, "company classifier retries lost")
    require("def has_read_only_information_request" in policy, "routing policy dependency missing")
    panel = text(ROOT / FILES[4])
    require("ChatAnswerVerification" not in panel, "verifier UI still rendered")
    require("Overview" in panel, "overview UI missing")
    require("Recommendations" in text(ROOT / FILES[6]), "recommendations UI missing")
    if len(sys.argv) > 1:
        target = Path(sys.argv[1]).resolve()
        require(target.is_dir(), "target checkout missing")
        for path in FILES:
            require((target / path).is_file(), "target counterpart missing: " + path)
        service = text(target / "backend/app/services/graph_chat/chat_service/service.py")
        require('agent_result.get("aiExplanation") is None' in service, "apply R4 missing-explanation handling first")
        require("classify_route(self.intent_classifier, self.routing_policy," in service,
                "R2 service/router call contract missing")
        workflow = text(target / "backend/app/services/ai_agent/langgraph_workflow/workflow.py")
        require("Full recalled long-term memory (historical only)" in workflow, "R2 reasoning evidence input missing")
        nodes = text(target / "backend/app/services/ai_agent/langgraph_workflow/nodes.py")
        require("correctedAiExplanation" in nodes and "self.verifier.verify" in nodes, "R3 verifier pipeline missing")
        for path in (target / "backend/app").rglob("*.py"):
            require(not any(token in text(path) for token in BANNED),
                    "active target provider reference: " + str(path.relative_to(target)))
        requirements = target / "backend/requirements.txt"
        if requirements.is_file():
            require(not any(token in text(requirements) for token in BANNED), "prohibited dependency in target")
    print("PRECHECK OK: R5 integrity, syntax, routing checks, company retries, and known prerequisites.")
    print("Compare live files and confirm R1-R4 were merged before copying.")


if __name__ == "__main__":
    main()

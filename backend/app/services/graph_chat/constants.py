"""Service-layer logic for constants."""

import re


DEFAULT_FOLLOW_UPS = [
    "List systems.",
    "What systems are affected by AUTH-SVC?",
    "What are the root causes of PAYMENTS-SVC?",
]

EXPLAINABLE_GRAPH_TOOLS = {"getDownstreamGraph", "listAffectedSystems", "listRootCauses"}
LOW_RISK_GRAPH_TOOLS = {"listSystems", "countSystems", "listProtocols", "listSystemTypes", "getSystemById"}
VERIFICATION_KEYWORD_PATTERN = re.compile(
    r"\b(because|caused by|cause of|likely|root cause|root-cause|root causes|impact|impacts|impacted)\b",
    re.IGNORECASE,
)

GRAPH_INTENT_CLASSIFIER_INSTRUCTIONS = [
    "Classify whether the user's message should use the dependency graph tools.",
    "The product is a system dependency graph viewer with read-only graph tools for systems, services, nodes, dependencies, affected/downstream impact, upstream root causes, protocols, edges, system types, and graph summaries.",
    "Classify natural phrasing as graph_query when it asks what breaks, who is hit, what is impacted, what depends on something, why something failed, or asks about graph inventory.",
    "Classify requests to look up, search, recall, retrieve, or check existing stored memory as graph_query with possibleGraphIntent memory_retrieval.",
    "Classify explicit requests to remember, save, store, or add historic incident reports, postmortems, root causes, resolutions, impact notes, or failure patterns as memory_curation.",
    "Classify greetings, thanks, general product help, or unrelated questions as generic_chat.",
    "Classify unclear graph references without enough detail as needs_clarification.",
    "Never approve writes, deletes, updates, or database mutation. Those are handled by a separate safety layer.",
    'Return JSON only in this shape: { "route": "graph_query|generic_chat|memory_curation|needs_clarification|unsupported", "confidence": 0.0, "reason": "...", "possibleGraphIntent": "impact_analysis|root_cause|inventory|protocol_filter|system_lookup|graph_summary|memory_retrieval|memory_curation|unknown" }',
]

NEEDS_CLARIFICATION_CONTEXT = {
    "reason": "The intent classifier needs more graph-specific detail.",
    "policy": "Ask for the missing graph detail without claiming database results were found.",
    "alternatives": [
        "Ask about a specific system ID.",
        "Ask for affected systems, root causes, protocols, or system types.",
        "Ask to list systems first.",
    ],
}

UNSUPPORTED_CONTEXT = {
    "reason": "The intent classifier marked the request unsupported.",
    "policy": "Explain that this request is outside the graph chatbot's supported read-only scope.",
    "alternatives": [
        "Ask about dependency graph inventory.",
        "Ask which systems are affected by a specific system.",
        "Ask for upstream root-cause candidates.",
    ],
}

GENERIC_CHAT_CONTEXT = {
    "reason": "The user asked a generic question that does not require graph tools.",
    "policy": "Answer conversationally as the system dependency viewer assistant. Do not claim graph query results were found.",
    "alternatives": [
        "List systems.",
        "Ask what systems are affected by a specific system.",
        "Ask for root-cause candidates for a specific system.",
    ],
}

SAFE_QUERY_FAILURE_CONTEXT = {
    "policy": "The backend could not safely run a graph query for this wording. Answer naturally without claiming database results were found.",
    "alternatives": [
        "Ask whether a specific system exists.",
        "Ask to show a system by its exact systemId.",
        "Ask to list systems, protocols, system types, or graph dependencies.",
    ],
}
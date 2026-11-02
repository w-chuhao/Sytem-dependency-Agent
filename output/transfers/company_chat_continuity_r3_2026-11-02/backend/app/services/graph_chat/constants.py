"""Service-layer logic for constants."""

import re

EXPLAINABLE_GRAPH_TOOLS = {"getDownstreamGraph", "listAffectedSystems", "listRootCauses"}
LOW_RISK_GRAPH_TOOLS = {"listSystems", "countSystems", "listSystemTypes", "getSystemById"}
VERIFICATION_KEYWORD_PATTERN = re.compile(
    r"\b(because|caused by|cause of|likely|root cause|root-cause|root causes|impact|impacts|impacted)\b",
    re.IGNORECASE,
)

GRAPH_INTENT_CLASSIFIER_INSTRUCTIONS = [
    "Classify whether the user's message should use the read-only investigation tools.",
    "graph_query is the shared internal-data investigation route, not a requirement to query Neo4j. Use it for internal documents, structured uploaded events/metrics, ingestion jobs, database reporting, historical memory and combinations of these sources. The investigation agent selects the tools.",
    "The product is a system dependency graph viewer with read-only graph tools for systems, nodes, dependencies, affected/downstream impact, upstream root causes, system types, and graph summaries.",
    "Classify natural phrasing as graph_query when it asks what breaks, who is hit, what is impacted, what depends on something, why something failed, asks about graph inventory, or asks about uploaded reports, mitigation actions, maintenance findings, procedures, or recommendations.",
    "Classify requests to look up, search, recall, retrieve, or check existing stored memory as graph_query with possibleGraphIntent memory_retrieval.",
    "Classify explicit requests to remember, save, store, or add historic incident reports, postmortems, root causes, resolutions, impact notes, or failure patterns as memory_curation.",
    "Classify greetings, thanks, general product help, or unrelated questions as generic_chat.",
    "When short-term session context is supplied, interpret the message in that conversation. Resolve implicit subjects and continuations semantically, including requests for advice, comparisons, corrections and saving prior discussion. Use graph_query for continuing an internal investigation; general conversational continuations may remain generic_chat. Honor explicit new subjects and topic changes. If retrieved context does not resolve the subject, ask for clarification rather than inventing it.",
    "Classify unclear graph references without enough detail as needs_clarification.",
    "For graph_query incident, outage, degradation, troubleshooting, or status messages, also extract an incidentFrame.",
    "Keep affectedSystemReference separate from affectedCapability. For example, in 'customer app login is down', the system reference is 'customer app' and the capability is 'login'.",
    "Do not invent a system, capability, symptom, cause, or remediation. Use null or an empty list when a field is not present.",
    "Never approve writes, deletes, updates, or database mutation. Those are handled by a separate safety layer.",
    'Return JSON only in this shape: { "route": "graph_query|generic_chat|memory_curation|needs_clarification|unsupported", "confidence": 0.0, "reason": "...", "possibleGraphIntent": "impact_analysis|root_cause|inventory|protocol_filter|system_lookup|graph_summary|memory_retrieval|memory_curation|unknown", "incidentFrame": { "affectedSystemReference": "string or null", "affectedCapability": "string or null", "symptoms": ["string"], "requestedInvestigation": "impact|root_cause|prior_resolution|status", "confidence": 0.0 } }',
]

NEEDS_CLARIFICATION_CONTEXT = {
    "reason": "The intent classifier needs more graph-specific detail.",
    "policy": "Ask for the missing graph detail without claiming database results were found.",
    "alternatives": [
        "Ask about a specific system ID.",
        "Ask for affected systems, root causes, or system types.",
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
        "Ask to list systems, system types, or graph dependencies.",
    ],
}

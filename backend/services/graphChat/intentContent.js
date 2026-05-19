export const SYSTEM_ID_INTENTS = new Set([
  "getSystemById",
  "getDownstreamGraph",
  "listAffectedSystems",
  "listRootCauses"
]);

export const HELP_INTENTS = new Set([
  "explainAddNode",
  "explainImportCsv",
  "explainImpactAnalysis",
  "explainRootCauseAnalysis",
  "explainProtocolFilter",
  "explainSystemTypeFilter"
]);

/**
 * Returns the supported graph-chat prompts and intent names shown to the model/UI.
 */
export function getChatbotCapabilities() {
  return {
    prompts: [
      "What systems are affected by AUTH-SVC?",
      "What are the root causes of PAYMENTS-SVC?",
      "How many nodes do I have?",
      "How many system types are there?",
      "How do I add a system?",
      "How do I import a CSV?",
      "Show the full graph.",
      "Show systems by type All-Star.",
      "Show edges by protocol Non-Rivals.",
      "Show system Shai Gilgeous-Alexander.",
      "What about the root causes?",
      "Now show its downstream graph."
    ],
    intents: [
      "listCapabilities",
      "getSystemById",
      "listSystems",
      "countSystems",
      "listSystemTypes",
      "getEdgesByProtocol",
      "getSystemsByType",
      "getDownstreamGraph",
      "listAffectedSystems",
      "listRootCauses",
      "getFullGraph",
      "explainAddNode",
      "explainImportCsv",
      "explainImpactAnalysis",
      "explainRootCauseAnalysis",
      "explainProtocolFilter",
      "explainSystemTypeFilter"
    ]
  };
}

/**
 * Returns static workflow help for product-support chatbot intents.
 */
export function getHelpContent(intent) {
  switch (intent) {
    case "explainAddNode":
      return {
        title: "Add system or edge",
        steps: [
          "Use the Add System / Edge panel.",
          "Enter a source system ID and choose its system type.",
          "Submit now to create only that source node, or add one or more edge rows first.",
          "Each edge row needs a target system ID, a protocol value, and an optional propagate flag.",
          "Submit to merge the source node and all listed outgoing AFFECTS relationships."
        ]
      };
    case "explainImportCsv":
      return {
        title: "Import CSV",
        steps: [
          "Open the Import CSV panel and load a file or paste CSV content.",
          "Use Preview import first to inspect how each row maps before writing to Neo4j.",
          "If Use Gemini row mapping is enabled, AI helps map messy row fields into source, target, type, protocol, and propagate.",
          "Apply import writes only rows that pass validation.",
          "Rows with missing fields or ambiguous system matches are skipped and returned with issues."
        ]
      };
    case "explainImpactAnalysis":
      return {
        title: "Affected systems",
        steps: [
          "Choose the Affected systems query mode.",
          "Select the system that is considered down.",
          "The backend follows outgoing AFFECTS paths and returns reachable downstream systems.",
          "Multi-hop paths only continue through relationships where propagate is true."
        ]
      };
    case "explainRootCauseAnalysis":
      return {
        title: "Possible root causes",
        steps: [
          "Choose the Possible root causes query mode.",
          "Select the failed system you want to inspect.",
          "The backend walks upstream through AFFECTS relationships and returns candidate origin systems.",
          "Results are ordered by the shortest path length to the failed system."
        ]
      };
    case "explainProtocolFilter":
      return {
        title: "Edges by protocol",
        steps: [
          "Choose the Edges by protocol mode.",
          "Pick or enter the protocol value to match.",
          "The backend returns direct AFFECTS edges whose stored protocol equals that value."
        ]
      };
    case "explainSystemTypeFilter":
      return {
        title: "Systems by type",
        steps: [
          "Choose the Systems by type mode.",
          "Pick the system type you want to filter on.",
          "The backend returns systems whose stored systemType equals that value."
        ]
      };
    default:
      return null;
  }
}

/**
 * Builds a user-facing clarification message for missing graph query parameters.
 */
export function buildClarificationAnswer(classification) {
  if (classification.intent === "getEdgesByProtocol") {
    return "I can run that query once you provide the protocol to match.";
  }

  if (classification.intent === "getSystemsByType") {
    return "I can run that query once you provide the system type to filter on.";
  }

  if (SYSTEM_ID_INTENTS.has(classification.intent)) {
    return "I can run that query once you tell me which system to inspect.";
  }

  return classification.message || "I need one more detail before I can query the graph.";
}

// Low-confidence semantic routes should not be executed blindly. This keeps the
// system on safe fixed queries while still surfacing Gemini's best guess.
/**
 * Decides whether a low-confidence semantic route should ask for clarification.
 */
export function shouldClarifyLowConfidence(classification) {
  return classification.status === "ok" && classification.confidence > 0 && classification.confidence < 0.45;
}

/**
 * Builds the default message for questions outside supported graph capabilities.
 */
export function buildUnsupportedAnswer() {
  return "I can answer graph questions about systems, affected systems, root causes, downstream dependencies, protocols, system types, and the full graph.";
}

/**
 * Builds deterministic fallback answer text from intent classification and graph data.
 */
export function buildFallbackAnswer(question, classification, data) {
  switch (classification.intent) {
    case "listCapabilities":
      return "I can inspect one system, list systems, filter by protocol or type, show downstream dependencies, show affected systems, show root causes, and show the full graph.";
    case "countSystems":
      return `There are ${data?.count ?? 0} systems in the graph.`;
    case "listSystemTypes":
      return Array.isArray(data) && data.length > 0
        ? `There are ${data.length} system types in the graph: ${data.join(", ")}.`
        : "No system types were returned from the graph.";
    case "explainAddNode":
      return "Use the Add System / Edge panel to create one source node and optionally add outgoing edges before saving.";
    case "explainImportCsv":
      return "Use the Import CSV panel to load or paste CSV content, preview the row mapping, and then apply the import if the preview looks correct.";
    case "explainImpactAnalysis":
      return "Affected systems mode shows the downstream blast radius of a selected system failure.";
    case "explainRootCauseAnalysis":
      return "Possible root causes mode walks upstream from a failed system to find candidate origin systems.";
    case "explainProtocolFilter":
      return "Edges by protocol mode filters direct relationships by their stored protocol value.";
    case "explainSystemTypeFilter":
      return "Systems by type mode returns nodes whose stored systemType matches the chosen value.";
    case "getSystemById":
      return data
        ? `I found ${classification.params.systemId}.`
        : `I did not find a stored system matching ${classification.params.systemId}.`;
    case "listSystems":
      return Array.isArray(data) && data.length > 0
        ? `I found ${data.length} systems in the graph.`
        : "No systems were returned from the graph.";
    case "getEdgesByProtocol":
      return Array.isArray(data) && data.length > 0
        ? `I found ${data.length} dependencies using ${classification.params.protocol}.`
        : `I did not find any dependencies using ${classification.params.protocol}.`;
    case "getSystemsByType":
      return Array.isArray(data) && data.length > 0
        ? `I found ${data.length} systems with type ${classification.params.systemType}.`
        : `I did not find any systems with type ${classification.params.systemType}.`;
    case "getDownstreamGraph":
      return Array.isArray(data) && data.length > 0
        ? `I found downstream dependencies for ${classification.params.systemId}.`
        : `I did not find downstream dependencies for ${classification.params.systemId}.`;
    case "listAffectedSystems":
      return Array.isArray(data) && data.length > 0
        ? `If ${classification.params.systemId} is down, ${data.length} downstream systems are affected.`
        : `I did not find affected systems for ${classification.params.systemId}.`;
    case "listRootCauses":
      return Array.isArray(data) && data.length > 0
        ? `I found ${data.length} possible upstream root causes for ${classification.params.systemId}.`
        : `I did not find upstream root causes for ${classification.params.systemId}.`;
    case "getFullGraph":
      if (data?.nodes && data?.edges) {
        return `I returned the full graph with ${data.nodes.length} nodes and ${data.edges.length} edges.`;
      }
      return "I returned the full graph.";
    default:
      return `I ran the graph query for: ${question}`;
  }
}

/**
 * Builds contextual follow-up suggestions for the completed graph-chat intent.
 */
export function buildFollowUpSuggestions(intent, params) {
  switch (intent) {
    case "explainAddNode":
      return ["How do I import a CSV?", "What can you do?", "Show the full graph."];
    case "explainImportCsv":
      return ["How does Use Gemini row mapping help?", "How do I add a system?", "What can you do?"];
    case "explainImpactAnalysis":
      return ["What systems are affected by AUTH-SVC?", "How does root cause analysis work?", "Show the full graph."];
    case "explainRootCauseAnalysis":
      return ["What are the root causes of PAYMENTS-SVC?", "How does affected systems mode work?", "Show the full graph."];
    case "explainProtocolFilter":
      return ["Show edges by protocol Non-Rivals.", "How does systems by type work?", "What can you do?"];
    case "explainSystemTypeFilter":
      return ["Show systems by type All-Star.", "How does protocol filter work?", "What can you do?"];
    case "getSystemById":
      return [
        `What systems are affected by ${params.systemId}?`,
        `What are the root causes of ${params.systemId}?`,
        `Show the downstream graph for ${params.systemId}.`
      ];
    case "countSystems":
      return ["List systems.", "How many system types are there?", "Show the full graph."];
    case "listSystemTypes":
      return ["Show systems by type internal.", "List systems.", "Show the full graph."];
    case "listAffectedSystems":
      return [
        `What are the root causes of ${params.systemId}?`,
        `Show system ${params.systemId}.`,
        "Show the full graph."
      ];
    case "listRootCauses":
      return [
        `Show system ${params.systemId}.`,
        `What systems are affected by ${params.systemId}?`,
        "Show the full graph."
      ];
    case "getEdgesByProtocol":
      return [`Show edges by protocol ${params.protocol}.`, "Show the full graph.", "List systems."];
    case "getSystemsByType":
      return [`Show systems by type ${params.systemType}.`, "List systems.", "Show the full graph."];
    default:
      return ["List systems.", "Show the full graph.", "What can you do?"];
  }
}

import { GoogleGenAI } from "@google/genai";
import { TEXT_TO_CYPHER_SYSTEM_PROMPT } from "../config/textToCypherPrompt.js";
import {
  getDownstreamGraph,
  getFullGraph,
  getSystemById,
  listAffectedSystems,
  listEdgesByProtocol,
  listRootCauses,
  listSystemCandidates,
  listSystems,
  listSystemsByType
} from "./graphService.js";

const GEMINI_MODEL = "gemini-2.5-flash-lite";
const SYSTEM_CANDIDATE_POOL_LIMIT = Number.parseInt(
  process.env.SYSTEM_CANDIDATE_POOL_LIMIT || "40",
  10
);
const MAX_CONVERSATION_TURNS = 6;
const SYSTEM_ID_INTENTS = new Set([
  "getSystemById",
  "getDownstreamGraph",
  "listAffectedSystems",
  "listRootCauses"
]);
const FOLLOW_UP_HINT_PATTERN =
  /\b(it|that|this|those|these|them|same|again|also|instead|what about|how about|and)\b/i;
const HELP_INTENTS = new Set([
  "explainAddNode",
  "explainImportCsv",
  "explainImpactAnalysis",
  "explainRootCauseAnalysis",
  "explainProtocolFilter",
  "explainSystemTypeFilter"
]);

function getAiClient() {
  const apiKey = process.env.GEMINI_API_KEY?.trim();

  if (!apiKey) {
    const error = new Error("GEMINI_API_KEY is not configured.");
    error.status = 500;
    throw error;
  }

  return new GoogleGenAI({ apiKey });
}

function parseJsonResponse(text) {
  const trimmed = String(text || "").trim();
  const fenced = trimmed.match(/```json\s*([\s\S]*?)```/i);
  const candidate = fenced?.[1] || trimmed;
  return JSON.parse(candidate);
}

function escapeRegex(value) {
  return String(value || "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

// Normalize punctuation, spacing, and case so approximate node names can be
// compared consistently against stored system IDs.
function normalizeIdentifier(value) {
  return String(value || "")
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "");
}

function tokenizeIdentifier(value) {
  return String(value || "")
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .map(token => token.trim())
    .filter(Boolean);
}

function normalizeConversationTurn(turn) {
  const role = turn?.role === "assistant" ? "assistant" : "user";
  const message = String(turn?.message || turn?.content || "").trim();
  const intent = typeof turn?.intent === "string" ? turn.intent : null;
  const answer = String(turn?.answer || "").trim();
  const params = {
    systemId: turn?.params?.systemId ? String(turn.params.systemId).trim() : null,
    protocol: turn?.params?.protocol ? String(turn.params.protocol).trim() : null,
    systemType: turn?.params?.systemType ? String(turn.params.systemType).trim() : null
  };

  if (!message && !answer && !intent && !params.systemId && !params.protocol && !params.systemType) {
    return null;
  }

  return {
    role,
    message,
    answer,
    intent,
    params
  };
}

// Keep only a short, structured history window so follow-up interpretation can
// reuse prior graph context without turning the route into an unbounded memory store.
function normalizeConversationHistory(history) {
  if (!Array.isArray(history)) {
    return [];
  }

  return history
    .map(normalizeConversationTurn)
    .filter(Boolean)
    .slice(-MAX_CONVERSATION_TURNS);
}

function buildIntentPrompt(question, history) {
  const recentConversation =
    history.length > 0
      ? JSON.stringify(
          history.map(turn => ({
            role: turn.role,
            message: turn.message,
            answer: turn.answer,
            intent: turn.intent,
            params: turn.params
          }))
        )
      : "[]";

  return [
    TEXT_TO_CYPHER_SYSTEM_PROMPT,
    "",
    `Recent conversation: ${recentConversation}`,
    `Current user question: ${question}`
  ].join("\n");
}

function buildAnswerPrompt(question, classification, data, history) {
  const recentConversation =
    history.length > 0
      ? JSON.stringify(
          history.map(turn => ({
            role: turn.role,
            message: turn.message,
            answer: turn.answer,
            intent: turn.intent,
            params: turn.params
          }))
        )
      : "[]";

  return [
    "You are a dependency graph assistant for an operator.",
    "Answer using only the grounded query result that is provided.",
    "Do not invent nodes, properties, counts, or causal claims not present in the data.",
    "Keep the answer concise, conversational, and easy to scan.",
    "If the result is empty, say so plainly and suggest one useful next question.",
    "",
    `Recent conversation: ${recentConversation}`,
    `Current user question: ${question}`,
    `Matched intent: ${classification.intent}`,
    `Resolved params: ${JSON.stringify(classification.params || {})}`,
    `Query result: ${JSON.stringify(data)}`,
    "",
    "Return plain text only."
  ].join("\n");
}

// Use a separate fallback prompt when the request is outside the structured
// graph intents. This lets Gemini behave like a product chatbot for the current
// dependency viewer without pretending it queried Neo4j.
function buildGeneralChatPrompt(question, history) {
  const recentConversation =
    history.length > 0
      ? JSON.stringify(
          history.map(turn => ({
            role: turn.role,
            message: turn.message,
            answer: turn.answer,
            intent: turn.intent,
            params: turn.params
          }))
        )
      : "[]";

  return [
    "You are the chatbot for a system dependency viewer project.",
    "The project lets operators inspect a Neo4j dependency graph, ask graph questions, add systems and edges, and import dependency CSV files.",
    "Answer like a helpful product assistant for this project.",
    "If the user asks about supported features, explain them in terms of this app.",
    "If the answer is not certain from the product context, give a concise best-effort answer and say that it is based on the current app behavior.",
    "Do not claim that you queried the database unless structured query results were provided.",
    "Keep the reply concise and practical.",
    "",
    `Recent conversation: ${recentConversation}`,
    `Current user question: ${question}`,
    "",
    "Return plain text only."
  ].join("\n");
}

function buildSuggestedQuestion(intent, originalQuestion, rawSystemId, canonicalSystemId) {
  const escaped = escapeRegex(rawSystemId);
  const replaced = escaped
    ? originalQuestion.replace(new RegExp(escaped, "i"), canonicalSystemId)
    : "";

  if (replaced && replaced !== originalQuestion) {
    return replaced;
  }

  switch (intent) {
    case "getSystemById":
      return `Show system ${canonicalSystemId}.`;
    case "getDownstreamGraph":
      return `Show the downstream graph for ${canonicalSystemId}.`;
    case "listRootCauses":
      return `What are the root causes of ${canonicalSystemId}?`;
    case "listAffectedSystems":
      return `What will happen if ${canonicalSystemId} is down?`;
    default:
      return canonicalSystemId;
  }
}

function scoreSystemCandidate(rawSystemId, candidate) {
  const rawLower = String(rawSystemId || "").toLowerCase().trim();
  const candidateLower = String(candidate || "").toLowerCase().trim();
  const rawNormalized = normalizeIdentifier(rawSystemId);
  const candidateNormalized = normalizeIdentifier(candidate);
  const rawTokens = tokenizeIdentifier(rawSystemId);
  const candidateTokens = tokenizeIdentifier(candidate);
  const reasons = [];
  let score = 0;

  if (!rawLower || !candidateLower) {
    return { score, reasons };
  }

  if (candidateLower === rawLower) {
    score += 100;
    reasons.push("Exact case-insensitive match");
  }

  if (candidateNormalized === rawNormalized) {
    score += 90;
    reasons.push("Normalized name match");
  }

  if (candidateLower.includes(rawLower) || rawLower.includes(candidateLower)) {
    score += 45;
    reasons.push("Direct text overlap");
  }

  if (
    rawNormalized &&
    candidateNormalized &&
    (candidateNormalized.includes(rawNormalized) || rawNormalized.includes(candidateNormalized))
  ) {
    score += 35;
    reasons.push("Normalized partial match");
  }

  if (rawTokens.length > 0) {
    const overlap = rawTokens.filter(token => candidateTokens.includes(token)).length;
    if (overlap > 0) {
      score += Math.round((overlap / rawTokens.length) * 30);
      reasons.push(`Token overlap ${overlap}/${rawTokens.length}`);
    }
  }

  return { score, reasons };
}

async function rankCandidatesWithGemini(question, rawSystemId, candidates) {
  if (candidates.length <= 1) {
    return [];
  }

  try {
    const ai = getAiClient();
    const prompt = [
      "Choose the most likely system IDs from the provided candidates.",
      "Use only the candidate IDs given. Do not invent new IDs.",
      "Return JSON only in the shape { \"ranked\": [\"ID1\", \"ID2\"] }.",
      "Prefer the candidate that best fits the full user sentence, not just the closest spelling.",
      `User question: ${question}`,
      `Requested system reference: ${rawSystemId}`,
      `Candidates: ${JSON.stringify(candidates)}`
    ].join("\n");

    const response = await ai.models.generateContent({
      model: GEMINI_MODEL,
      contents: prompt
    });

    const parsed = parseJsonResponse(response.text);
    return Array.isArray(parsed?.ranked)
      ? parsed.ranked.filter(candidate => candidates.includes(candidate))
      : [];
  } catch {
    return [];
  }
}

async function findSystemCandidates(question, intent, rawSystemId) {
  const dbCandidates = await listSystemCandidates(rawSystemId, SYSTEM_CANDIDATE_POOL_LIMIT);
  const candidatePool = dbCandidates.length > 0 ? dbCandidates : await listSystems();
  const exactMatch = candidatePool.find(
    systemId => systemId.toLowerCase() === rawSystemId.toLowerCase()
  );

  if (exactMatch) {
    return {
      resolvedSystemId: exactMatch,
      candidates: []
    };
  }

  const scored = candidatePool
    .map((systemId, index) => {
      const { score, reasons } = scoreSystemCandidate(rawSystemId, systemId);
      const dbRankBoost = dbCandidates.length > 0 ? Math.max(0, 20 - index * 2) : 0;

      return {
        systemId,
        score: score + dbRankBoost,
        reasons:
          dbRankBoost > 0 ? [...reasons, `Neo4j shortlist rank boost +${dbRankBoost}`] : reasons
      };
    })
    .filter(candidate => candidate.score > 0)
    .sort((left, right) => right.score - left.score || left.systemId.localeCompare(right.systemId))
    .slice(0, 6);

  if (scored.length === 0) {
    return {
      resolvedSystemId: null,
      candidates: []
    };
  }

  const geminiRanking = await rankCandidatesWithGemini(
    question,
    rawSystemId,
    scored.map(candidate => candidate.systemId)
  );

  const ranked = scored
    .map(candidate => {
      const geminiIndex = geminiRanking.indexOf(candidate.systemId);
      const geminiBoost = geminiIndex >= 0 ? 20 - geminiIndex * 4 : 0;
      const reasons = [...candidate.reasons];

      if (geminiIndex >= 0) {
        reasons.push(`Gemini ranked #${geminiIndex + 1}`);
      }

      return {
        ...candidate,
        score: candidate.score + geminiBoost,
        reasons,
        suggestedQuestion: buildSuggestedQuestion(
          intent,
          question,
          rawSystemId,
          candidate.systemId
        )
      };
    })
    .sort((left, right) => right.score - left.score || left.systemId.localeCompare(right.systemId));

  return {
    resolvedSystemId: null,
    candidates: ranked
  };
}

function deriveConversationContext(history) {
  const context = {
    lastIntent: null,
    systemId: null,
    protocol: null,
    systemType: null
  };

  for (let index = history.length - 1; index >= 0; index -= 1) {
    const turn = history[index];

    if (!context.lastIntent && turn.intent) {
      context.lastIntent = turn.intent;
    }

    if (!context.systemId && turn.params?.systemId) {
      context.systemId = turn.params.systemId;
    }

    if (!context.protocol && turn.params?.protocol) {
      context.protocol = turn.params.protocol;
    }

    if (!context.systemType && turn.params?.systemType) {
      context.systemType = turn.params.systemType;
    }

    if (context.lastIntent && context.systemId && context.protocol && context.systemType) {
      break;
    }
  }

  return context;
}

function isLikelyFollowUp(question) {
  return FOLLOW_UP_HINT_PATTERN.test(String(question || "").toLowerCase());
}

function applyConversationFallback(question, classification, history) {
  const context = deriveConversationContext(history);
  const next = {
    ...classification,
    params: {
      systemId: classification?.params?.systemId || null,
      protocol: classification?.params?.protocol || null,
      systemType: classification?.params?.systemType || null
    }
  };

  if (!isLikelyFollowUp(question)) {
    return next;
  }

  if (SYSTEM_ID_INTENTS.has(next.intent) && !next.params.systemId && context.systemId) {
    next.params.systemId = context.systemId;
    next.status = "ok";
    next.message = `Reused ${context.systemId} from the previous turn.`;
  }

  if (next.intent === "getEdgesByProtocol" && !next.params.protocol && context.protocol) {
    next.params.protocol = context.protocol;
    next.status = "ok";
    next.message = `Reused protocol ${context.protocol} from the previous turn.`;
  }

  if (next.intent === "getSystemsByType" && !next.params.systemType && context.systemType) {
    next.params.systemType = context.systemType;
    next.status = "ok";
    next.message = `Reused system type ${context.systemType} from the previous turn.`;
  }

  return next;
}

/**
 * Resolve one free-form system reference against the current graph.
 *
 * This helper is shared by the chatbot and CSV import paths so both features
 * apply the same Neo4j shortlist, local fuzzy score, and Gemini rerank logic.
 * For imports, "no candidates" means the caller may intentionally create a new
 * node, while "ambiguous candidates" means the caller should pause and review.
 *
 * @param {string} question
 * @param {string} rawSystemId
 * @returns {Promise<{
 *   status: "resolved" | "new_node" | "ambiguous",
 *   resolvedSystemId: string | null,
 *   candidates: { systemId: string, reasons: string[], score?: number, suggestedQuestion?: string }[]
 * }>}
 */
export async function resolveSystemReference(question, rawSystemId) {
  const trimmedSystemId = String(rawSystemId || "").trim();

  if (!trimmedSystemId) {
    return {
      status: "new_node",
      resolvedSystemId: null,
      candidates: []
    };
  }

  const resolution = await findSystemCandidates(question, "getSystemById", trimmedSystemId);

  if (resolution.resolvedSystemId) {
    return {
      status: "resolved",
      resolvedSystemId: resolution.resolvedSystemId,
      candidates: []
    };
  }

  if (resolution.candidates.length === 0) {
    return {
      status: "new_node",
      resolvedSystemId: null,
      candidates: []
    };
  }

  const [topCandidate, secondCandidate] = resolution.candidates;
  const normalizedTopMatch =
    normalizeIdentifier(topCandidate.systemId) === normalizeIdentifier(trimmedSystemId);
  const scoreGap = topCandidate.score - (secondCandidate ? secondCandidate.score : 0);

  if (normalizedTopMatch || topCandidate.score >= 140 || scoreGap >= 25) {
    return {
      status: "resolved",
      resolvedSystemId: topCandidate.systemId,
      candidates: resolution.candidates
    };
  }

  return {
    status: "ambiguous",
    resolvedSystemId: null,
    candidates: resolution.candidates
  };
}

function classifyQuestionHeuristically(question, history = []) {
  const text = String(question || "").trim();
  const normalized = text.toLowerCase();
  const params = {
    systemId: null,
    protocol: null,
    systemType: null
  };

  const quotedValue =
    text.match(/["']([^"']+)["']/)?.[1] ||
    text.match(/\b([A-Z][A-Z0-9_-]{1,})\b/)?.[1] ||
    text.match(/(?:if|of|for|show|system)\s+([A-Za-z0-9_\- ]{3,})/i)?.[1]?.trim() ||
    null;

  const trailingValue = pattern => text.match(pattern)?.[1]?.trim() || null;
  let classification;

  if (/\bwhat can you do\b|\bhelp\b|\bsupported queries\b|\bcapabilities\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "listCapabilities",
      params,
      message: "Mapped to chatbot capability listing."
    };
  } else if (
    /\bhow\b.*\b(add|create)\b.*\b(node|system|edge)\b|\badd system\b|\badd node\b|\bcreate edge\b/.test(
      normalized
    )
  ) {
    classification = {
      status: "ok",
      intent: "explainAddNode",
      params,
      message: "Explaining how to add a system or edge."
    };
  } else if (
    /\b(import|upload)\b.*\bcsv\b|\buse ai\b.*\bimport\b|\bcsv\b.*\bmapping\b/.test(normalized)
  ) {
    classification = {
      status: "ok",
      intent: "explainImportCsv",
      params,
      message: "Explaining the CSV import workflow."
    };
  } else if (
    /\bimpact analysis\b|\baffected systems\b|\bblast radius\b|\bwhat is impacted\b/.test(normalized)
  ) {
    classification = {
      status: "ok",
      intent: "explainImpactAnalysis",
      params,
      message: "Explaining affected-systems analysis."
    };
  } else if (/\broot cause analysis\b|\bpossible root causes\b|\bfind root causes\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "explainRootCauseAnalysis",
      params,
      message: "Explaining root-cause analysis."
    };
  } else if (/\bprotocol filter\b|\bquery by protocol\b|\bfilter by protocol\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "explainProtocolFilter",
      params,
      message: "Explaining the protocol filter."
    };
  } else if (/\bsystems by type\b|\bfilter by type\b|\bquery by type\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "explainSystemTypeFilter",
      params,
      message: "Explaining the system-type filter."
    };
  } else if (/\bfull graph\b|\bentire graph\b|\ball nodes\b|\ball edges\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "getFullGraph",
      params,
      message: "Mapped to full graph."
    };
  } else if (/\blist systems\b|\bshow systems\b|\ball systems\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "listSystems",
      params,
      message: "Mapped to system listing."
    };
  } else if (/\bprotocol\b/.test(normalized)) {
    params.protocol = quotedValue || trailingValue(/protocol\s+([A-Za-z0-9_\- ]+)/i);
    classification = params.protocol
      ? {
          status: "ok",
          intent: "getEdgesByProtocol",
          params,
          message: `Finding edges with protocol ${params.protocol}.`
        }
      : {
          status: "needs_clarification",
          intent: "getEdgesByProtocol",
          params,
          message: "Provide a protocol value."
        };
  } else if (/\btype\b/.test(normalized)) {
    params.systemType = quotedValue || trailingValue(/type\s+([A-Za-z0-9_\- ]+)/i);
    classification = params.systemType
      ? {
          status: "ok",
          intent: "getSystemsByType",
          params,
          message: `Finding systems with type ${params.systemType}.`
        }
      : {
          status: "needs_clarification",
          intent: "getSystemsByType",
          params,
          message: "Provide a system type."
        };
  } else if (/\broot cause\b|\broot causes\b|\bupstream cause\b/.test(normalized)) {
    params.systemId = quotedValue;
    classification = params.systemId
      ? {
          status: "ok",
          intent: "listRootCauses",
          params,
          message: `Finding root causes for ${params.systemId}.`
        }
      : {
          status: "needs_clarification",
          intent: "listRootCauses",
          params,
          message: "Provide a systemId."
        };
  } else if (/\baffected\b|\bimpact\b|\baffects\b|\bwhat will happen\b|\bis down\b/.test(normalized)) {
    params.systemId = quotedValue;
    classification = params.systemId
      ? {
          status: "ok",
          intent: "listAffectedSystems",
          params,
          message: `Finding systems affected by ${params.systemId} being down.`
        }
      : {
          status: "needs_clarification",
          intent: "listAffectedSystems",
          params,
          message: "Provide a systemId."
        };
  } else if (/\bdownstream\b/.test(normalized)) {
    params.systemId = quotedValue;
    classification = params.systemId
      ? {
          status: "ok",
          intent: "getDownstreamGraph",
          params,
          message: `Finding the downstream graph for ${params.systemId}.`
        }
      : {
          status: "needs_clarification",
          intent: "getDownstreamGraph",
          params,
          message: "Provide a systemId."
        };
  } else if (/\bsystem\b|\bdetails\b/.test(normalized)) {
    params.systemId = quotedValue;
    classification = params.systemId
      ? {
          status: "ok",
          intent: "getSystemById",
          params,
          message: `Finding the node details for ${params.systemId}.`
        }
      : {
          status: "needs_clarification",
          intent: "getSystemById",
          params,
          message: "Provide a systemId."
        };
  } else {
    classification = {
      status: "unsupported",
      intent: null,
      params,
      message: "This chatbot currently supports only the predefined graph queries."
    };
  }

  return applyConversationFallback(question, classification, history);
}

async function classifyQuestion(question, history = []) {
  try {
    const ai = getAiClient();
    const response = await ai.models.generateContent({
      model: GEMINI_MODEL,
      contents: buildIntentPrompt(question, history)
    });

    const parsed = parseJsonResponse(response.text);
    return applyConversationFallback(question, parsed, history);
  } catch {
    return classifyQuestionHeuristically(question, history);
  }
}

function getChatbotCapabilities() {
  return {
    prompts: [
      "What systems are affected by AUTH-SVC?",
      "What are the root causes of PAYMENTS-SVC?",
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

function getHelpContent(intent) {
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

async function executeIntent(intent, params) {
  switch (intent) {
    case "getSystemById":
      return getSystemById(params.systemId);
    case "listSystems":
      return listSystems();
    case "getEdgesByProtocol":
      return listEdgesByProtocol(params.protocol);
    case "getSystemsByType":
      return listSystemsByType(params.systemType);
    case "getDownstreamGraph":
      return getDownstreamGraph(params.systemId);
    case "listAffectedSystems":
      return listAffectedSystems(params.systemId);
    case "listRootCauses":
      return listRootCauses(params.systemId);
    case "getFullGraph":
      return getFullGraph();
    case "listCapabilities":
      return getChatbotCapabilities();
    case "explainAddNode":
    case "explainImportCsv":
    case "explainImpactAnalysis":
    case "explainRootCauseAnalysis":
    case "explainProtocolFilter":
    case "explainSystemTypeFilter":
      return getHelpContent(intent);
    default: {
      const error = new Error("Unsupported graph intent.");
      error.status = 400;
      throw error;
    }
  }
}

function buildClarificationAnswer(classification) {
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

function buildUnsupportedAnswer() {
  return "I can answer graph questions about systems, affected systems, root causes, downstream dependencies, protocols, system types, and the full graph.";
}

function buildFallbackAnswer(question, classification, data) {
  switch (classification.intent) {
    case "listCapabilities":
      return "I can inspect one system, list systems, filter by protocol or type, show downstream dependencies, show affected systems, show root causes, and show the full graph.";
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

// Keep the natural-language answer grounded in the real query result. If Gemini
// is unavailable, fall back to a deterministic summary instead of failing the route.
async function synthesizeAnswer(question, classification, data, history) {
  try {
    const ai = getAiClient();
    const response = await ai.models.generateContent({
      model: GEMINI_MODEL,
      contents: buildAnswerPrompt(question, classification, data, history)
    });

    const answer = String(response.text || "").trim();
    return answer || buildFallbackAnswer(question, classification, data);
  } catch {
    return buildFallbackAnswer(question, classification, data);
  }
}

// When a request falls outside the supported structured intents, fall back to
// a normal Gemini chatbot reply that stays scoped to this dependency project.
async function synthesizeGeneralChatAnswer(question, history) {
  try {
    const ai = getAiClient();
    const response = await ai.models.generateContent({
      model: GEMINI_MODEL,
      contents: buildGeneralChatPrompt(question, history)
    });

    const answer = String(response.text || "").trim();
    return answer || buildUnsupportedAnswer();
  } catch {
    return buildUnsupportedAnswer();
  }
}

function buildFollowUpSuggestions(intent, params) {
  switch (intent) {
    case "explainAddNode":
      return [
        "How do I import a CSV?",
        "What can you do?",
        "Show the full graph."
      ];
    case "explainImportCsv":
      return [
        "How does Use Gemini row mapping help?",
        "How do I add a system?",
        "What can you do?"
      ];
    case "explainImpactAnalysis":
      return [
        "What systems are affected by AUTH-SVC?",
        "How does root cause analysis work?",
        "Show the full graph."
      ];
    case "explainRootCauseAnalysis":
      return [
        "What are the root causes of PAYMENTS-SVC?",
        "How does affected systems mode work?",
        "Show the full graph."
      ];
    case "explainProtocolFilter":
      return [
        "Show edges by protocol Non-Rivals.",
        "How does systems by type work?",
        "What can you do?"
      ];
    case "explainSystemTypeFilter":
      return [
        "Show systems by type All-Star.",
        "How does protocol filter work?",
        "What can you do?"
      ];
    case "getSystemById":
      return [
        `What systems are affected by ${params.systemId}?`,
        `What are the root causes of ${params.systemId}?`,
        `Show the downstream graph for ${params.systemId}.`
      ];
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
      return [
        `Show edges by protocol ${params.protocol}.`,
        "Show the full graph.",
        "List systems."
      ];
    case "getSystemsByType":
      return [
        `Show systems by type ${params.systemType}.`,
        "List systems.",
        "Show the full graph."
      ];
    default:
      return ["List systems.", "Show the full graph.", "What can you do?"];
  }
}

// Return the matched routing metadata, the grounded query result, and a short
// natural-language answer so the frontend can behave more like a chat client.
export async function answerGraphQuery(question, history = []) {
  const normalizedHistory = normalizeConversationHistory(history);
  const classification = await classifyQuestion(question, normalizedHistory);

  if (classification.status === "unsupported" || !classification.intent) {
    const answer = await synthesizeGeneralChatAnswer(question, normalizedHistory);
    return {
      ...classification,
      answer,
      followUpSuggestions: getChatbotCapabilities().prompts.slice(0, 3)
    };
  }

  if (classification.status !== "ok") {
    return {
      ...classification,
      answer: buildClarificationAnswer(classification),
      followUpSuggestions: getChatbotCapabilities().prompts.slice(0, 3)
    };
  }

  if (HELP_INTENTS.has(classification.intent)) {
    const data = getHelpContent(classification.intent);
    const answer = await synthesizeAnswer(
      question,
      classification,
      data,
      normalizedHistory
    );

    return {
      ...classification,
      data,
      answer,
      followUpSuggestions: buildFollowUpSuggestions(classification.intent, classification.params || {})
    };
  }

  const resolvedClassification = {
    ...classification,
    params: {
      systemId: classification?.params?.systemId || null,
      protocol: classification?.params?.protocol || null,
      systemType: classification?.params?.systemType || null
    }
  };

  if (SYSTEM_ID_INTENTS.has(resolvedClassification.intent) && resolvedClassification.params.systemId) {
    const resolution = await findSystemCandidates(
      question,
      resolvedClassification.intent,
      resolvedClassification.params.systemId
    );

    if (resolution.resolvedSystemId) {
      resolvedClassification.params.systemId = resolution.resolvedSystemId;
    } else if (resolution.candidates.length > 0) {
      return {
        ...resolvedClassification,
        status: "needs_clarification",
        message: `I found probable node matches for "${resolvedClassification.params.systemId}". Choose one to rerun the query.`,
        answer: `I found several plausible graph nodes for ${resolvedClassification.params.systemId}. Pick one of the suggested nodes so I can run the right query.`,
        candidates: resolution.candidates.map(candidate => ({
          systemId: candidate.systemId,
          reasons: candidate.reasons,
          suggestedQuestion: candidate.suggestedQuestion
        })),
        followUpSuggestions: resolution.candidates
          .map(candidate => candidate.suggestedQuestion)
          .filter(Boolean)
          .slice(0, 3)
      };
    }
  }

  const data = await executeIntent(resolvedClassification.intent, resolvedClassification.params || {});
  const answer = await synthesizeAnswer(
    question,
    resolvedClassification,
    data,
    normalizedHistory
  );

  return {
    ...resolvedClassification,
    data,
    answer,
    followUpSuggestions: buildFollowUpSuggestions(
      resolvedClassification.intent,
      resolvedClassification.params || {}
    )
  };
}

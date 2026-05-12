import { GoogleGenAI } from "@google/genai";
import {
  getDownstreamGraph,
  getFullGraph,
  getSystemById,
  listAffectedSystems,
  listEdgesByProtocol,
  listRootCauses,
  listSystemCandidates,
  listSystems,
  listSystemTypes,
  listSystemsByType
} from "./graphService.js";
import { graphChatPromptBuilder } from "./graphChat/GraphChatPromptBuilder.js";
import {
  applyConversationFallback,
  normalizeConversationHistory,
  normalizeIntentClassifierOutput
} from "./graphChat/historyUtils.js";
import {
  HELP_INTENTS,
  SYSTEM_ID_INTENTS,
  buildClarificationAnswer,
  buildFallbackAnswer,
  buildFollowUpSuggestions,
  buildUnsupportedAnswer,
  getChatbotCapabilities,
  getHelpContent,
  shouldClarifyLowConfidence
} from "./graphChat/intentContent.js";

const GEMINI_MODEL = "gemini-2.5-flash-lite";
const SYSTEM_CANDIDATE_POOL_LIMIT = Number.parseInt(
  process.env.SYSTEM_CANDIDATE_POOL_LIMIT || "40",
  10
);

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
    // Gemini is used here only as a reranker over real Neo4j node IDs. The
    // prompt forbids new IDs, and the parsed result is filtered back against the
    // original candidate list before it can influence scoring.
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
  // Entity resolution is deliberately grounded in the database before Gemini is
  // involved. Neo4j returns a shortlist, local scoring handles obvious spelling
  // and formatting variants, and Gemini only helps order ambiguous candidates.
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
  const adjectiveSystemType =
    text.match(/\b(?:list|show|find|get)\s+(?:all\s+)?([A-Za-z0-9_-]+)\s+systems?\b/i)?.[1] ||
    null;
  let classification;

  if (/\bwhat can you do\b|\bhelp\b|\bsupported queries\b|\bcapabilities\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "listCapabilities",
      params,
      message: "Mapped to chatbot capability listing.",
      confidence: 0.95,
      reason: "Direct capability/help wording.",
      alternatives: []
    };
  } else if (
    /\bhow many\b.*\bsystem\s+types?\b|\b(system\s+)?types?\b.*\b(count|exist|available|there)\b|\blist\b.*\bsystem\s+types?\b|\bshow\b.*\bsystem\s+types?\b|\bwhat\b.*\bsystem\s+types?\b/.test(
      normalized
    )
  ) {
    classification = {
      status: "ok",
      intent: "listSystemTypes",
      params,
      message: "Listing stored system types and counts.",
      confidence: 0.9,
      reason: "Question asks for distinct systemType values or their count.",
      alternatives: ["getSystemsByType", "countSystems"]
    };
  } else if (
    /\bhow many\b.*\b(nodes|systems)\b|\b(node|system)\s+count\b|\bcount\b.*\b(nodes|systems)\b/.test(
      normalized
    )
  ) {
    classification = {
      status: "ok",
      intent: "countSystems",
      params,
      message: "Counting stored systems in the graph.",
      confidence: 0.95,
      reason: "Direct count wording for nodes or systems.",
      alternatives: ["listSystems", "getFullGraph"]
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
      message: "Explaining how to add a system or edge.",
      confidence: 0.92,
      reason: "UI help wording about adding nodes or edges.",
      alternatives: []
    };
  } else if (
    /\b(import|upload)\b.*\bcsv\b|\buse ai\b.*\bimport\b|\bcsv\b.*\bmapping\b/.test(normalized)
  ) {
    classification = {
      status: "ok",
      intent: "explainImportCsv",
      params,
      message: "Explaining the CSV import workflow.",
      confidence: 0.92,
      reason: "UI help wording about CSV import.",
      alternatives: []
    };
  } else if (
    /\bimpact analysis\b|\baffected systems\b|\bblast radius\b|\bwhat is impacted\b/.test(normalized)
  ) {
    classification = {
      status: "ok",
      intent: "explainImpactAnalysis",
      params,
      message: "Explaining affected-systems analysis.",
      confidence: 0.88,
      reason: "Question is about the affected-systems mode itself.",
      alternatives: ["listAffectedSystems"]
    };
  } else if (/\broot cause analysis\b|\bpossible root causes\b|\bfind root causes\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "explainRootCauseAnalysis",
      params,
      message: "Explaining root-cause analysis.",
      confidence: 0.88,
      reason: "Question is about the root-cause mode itself.",
      alternatives: ["listRootCauses"]
    };
  } else if (/\bprotocol filter\b|\bquery by protocol\b|\bfilter by protocol\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "explainProtocolFilter",
      params,
      message: "Explaining the protocol filter.",
      confidence: 0.88,
      reason: "Question is about protocol filtering in the UI.",
      alternatives: ["getEdgesByProtocol"]
    };
  } else if (/\bsystems by type\b|\bfilter by type\b|\bquery by type\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "explainSystemTypeFilter",
      params,
      message: "Explaining the system-type filter.",
      confidence: 0.88,
      reason: "Question is about type-based filtering in the UI.",
      alternatives: ["getSystemsByType"]
    };
  } else if (/\bfull graph\b|\bentire graph\b|\ball nodes\b|\ball edges\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "getFullGraph",
      params,
      message: "Mapped to full graph.",
      confidence: 0.95,
      reason: "Direct request for the entire graph.",
      alternatives: ["listSystems"]
    };
  } else if (adjectiveSystemType && !["all", "stored", "existing"].includes(adjectiveSystemType.toLowerCase())) {
    classification = {
      status: "ok",
      intent: "getSystemsByType",
      params: {
        ...params,
        systemType: adjectiveSystemType
      },
      message: `Finding systems with type ${adjectiveSystemType}.`,
      confidence: 0.8,
      reason: "Adjective before systems was interpreted as a systemType filter.",
      alternatives: ["listSystems"]
    };
  } else if (/\blist systems\b|\bshow systems\b|\ball systems\b/.test(normalized)) {
    classification = {
      status: "ok",
      intent: "listSystems",
      params,
      message: "Mapped to system listing.",
      confidence: 0.95,
      reason: "Direct request to list systems.",
      alternatives: ["countSystems"]
    };
  } else if (/\bprotocol\b/.test(normalized)) {
    params.protocol = quotedValue || trailingValue(/protocol\s+([A-Za-z0-9_\- ]+)/i);
    classification = params.protocol
      ? {
          status: "ok",
          intent: "getEdgesByProtocol",
          params,
          message: `Finding edges with protocol ${params.protocol}.`,
          confidence: 0.82,
          reason: "Protocol-specific filtering request.",
          alternatives: ["explainProtocolFilter"]
        }
      : {
          status: "needs_clarification",
          intent: "getEdgesByProtocol",
          params,
          message: "Provide a protocol value.",
          confidence: 0.82,
          reason: "Protocol filter requested but no protocol value was found.",
          alternatives: ["explainProtocolFilter"]
        };
  } else if (/\btype\b/.test(normalized)) {
    params.systemType = quotedValue || trailingValue(/type\s+([A-Za-z0-9_\- ]+)/i);
    classification = params.systemType
      ? {
          status: "ok",
          intent: "getSystemsByType",
          params,
          message: `Finding systems with type ${params.systemType}.`,
          confidence: 0.82,
          reason: "Type-based filtering request.",
          alternatives: ["explainSystemTypeFilter"]
        }
      : {
          status: "needs_clarification",
          intent: "getSystemsByType",
          params,
          message: "Provide a system type.",
          confidence: 0.82,
          reason: "Type filter requested but no type value was found.",
          alternatives: ["explainSystemTypeFilter"]
        };
  } else if (/\broot cause\b|\broot causes\b|\bupstream cause\b/.test(normalized)) {
    params.systemId = quotedValue;
    classification = params.systemId
      ? {
          status: "ok",
          intent: "listRootCauses",
          params,
          message: `Finding root causes for ${params.systemId}.`,
          confidence: 0.86,
          reason: "Upstream-cause wording maps to root-cause analysis.",
          alternatives: ["explainRootCauseAnalysis"]
        }
      : {
          status: "needs_clarification",
          intent: "listRootCauses",
          params,
          message: "Provide a systemId.",
          confidence: 0.86,
          reason: "Root-cause question detected but no system reference was found.",
          alternatives: ["explainRootCauseAnalysis"]
        };
  } else if (/\baffected\b|\bimpact\b|\baffects\b|\bwhat will happen\b|\bis down\b/.test(normalized)) {
    params.systemId = quotedValue;
    classification = params.systemId
      ? {
          status: "ok",
          intent: "listAffectedSystems",
          params,
          message: `Finding systems affected by ${params.systemId} being down.`,
          confidence: 0.86,
          reason: "Dependency-impact wording maps to affected systems.",
          alternatives: ["getDownstreamGraph", "explainImpactAnalysis"]
        }
      : {
          status: "needs_clarification",
          intent: "listAffectedSystems",
          params,
          message: "Provide a systemId.",
          confidence: 0.86,
          reason: "Impact question detected but no system reference was found.",
          alternatives: ["explainImpactAnalysis"]
        };
  } else if (/\bdownstream\b/.test(normalized)) {
    params.systemId = quotedValue;
    classification = params.systemId
      ? {
          status: "ok",
          intent: "getDownstreamGraph",
          params,
          message: `Finding the downstream graph for ${params.systemId}.`,
          confidence: 0.84,
          reason: "Direct downstream wording maps to the immediate downstream graph.",
          alternatives: ["listAffectedSystems"]
        }
      : {
          status: "needs_clarification",
          intent: "getDownstreamGraph",
          params,
          message: "Provide a systemId.",
          confidence: 0.84,
          reason: "Downstream query detected but no system reference was found.",
          alternatives: ["listAffectedSystems"]
        };
  } else if (/\bsystem\b|\bdetails\b/.test(normalized)) {
    params.systemId = quotedValue;
    classification = params.systemId
      ? {
          status: "ok",
          intent: "getSystemById",
          params,
          message: `Finding the node details for ${params.systemId}.`,
          confidence: 0.82,
          reason: "System-inspection wording maps to node details.",
          alternatives: ["listSystems"]
        }
      : {
          status: "needs_clarification",
          intent: "getSystemById",
          params,
          message: "Provide a systemId.",
          confidence: 0.82,
          reason: "System-inspection request detected but no system reference was found.",
          alternatives: ["listSystems"]
        };
  } else {
    classification = {
      status: "unsupported",
      intent: null,
      params,
      message: "This chatbot currently supports only the predefined graph queries.",
      confidence: 0,
      reason: "No supported graph capability was recognized.",
      alternatives: []
    };
  }

  return applyConversationFallback(question, classification, history, SYSTEM_ID_INTENTS);
}

function isSystemTypeSummaryQuestion(question) {
  const normalized = String(question || "").toLowerCase();

  return (
    /\bsystem\s+types?\b/.test(normalized) &&
    /\b(how many|what|which|list|show|available|exist|there|ther|type distribution)\b/.test(
      normalized
    )
  );
}

function buildSystemTypeSummaryClassification() {
  return {
    status: "ok",
    intent: "listSystemTypes",
    params: {
      systemId: null,
      protocol: null,
      systemType: null
    },
    message: "Listing stored system types from Neo4j.",
    confidence: 0.98,
    reason: "Question asks for available systemType values.",
    alternatives: ["getSystemsByType", "countSystems"]
  };
}

async function classifyQuestion(question, history = []) {
  if (isSystemTypeSummaryQuestion(question)) {
    return buildSystemTypeSummaryClassification();
  }

  try {
    const ai = getAiClient();
    // Preferred classifier path: Gemini reads the controlled system prompt and
    // returns JSON describing the intended graph operation. Invalid JSON or any
    // upstream error falls through to local regex routing below.
    const response = await ai.models.generateContent({
      model: GEMINI_MODEL,
      contents: graphChatPromptBuilder.buildIntentPrompt(question, history)
    });

    const parsed = normalizeIntentClassifierOutput(parseJsonResponse(response.text));
    return applyConversationFallback(question, parsed, history, SYSTEM_ID_INTENTS);
  } catch {
    return classifyQuestionHeuristically(question, history);
  }
}

async function executeIntent(intent, params) {
  // This is the only place where a chatbot intent becomes database work. Each
  // case calls a known service function backed by parameterized Cypher in
  // graphQueries.js; model text is never executed as a query.
  switch (intent) {
    case "getSystemById":
      return getSystemById(params.systemId);
    case "listSystems":
      return listSystems();
    case "countSystems": {
      // Count through the existing listSystems read path so the new chat
      // capability stays aligned with the same canonical node set as the UI.
      const systems = await listSystems();
      return {
        count: systems.length,
        label: "systems"
      };
    }
    case "listSystemTypes":
      return listSystemTypes();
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

// Keep the natural-language answer grounded in the real query result. If Gemini
// is unavailable, fall back to a deterministic summary instead of failing the route.
async function synthesizeAnswer(question, classification, data, history) {
  try {
    const ai = getAiClient();
    const response = await ai.models.generateContent({
      model: GEMINI_MODEL,
      contents: graphChatPromptBuilder.buildAnswerPrompt(question, classification, data, history)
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
      contents: graphChatPromptBuilder.buildGeneralChatPrompt(question, history)
    });

    const answer = String(response.text || "").trim();
    return answer || buildUnsupportedAnswer();
  } catch {
    return buildUnsupportedAnswer();
  }
}

// Return the matched routing metadata, the grounded query result, and a short
// natural-language answer so the frontend can behave more like a chat client.
export async function answerGraphQuery(question, history = []) {
  // The route is organized as classify -> clarify/resolve -> execute fixed
  // query -> synthesize answer. Returning the intermediate intent metadata lets
  // the UI show how the natural-language request was interpreted.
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

  if (shouldClarifyLowConfidence(classification)) {
    return {
      ...classification,
      status: "needs_clarification",
      message:
        classification.message ||
        "I found a probable graph route, but the intent match is not strong enough to run automatically.",
      answer:
        classification.reason
          ? `I think this is closest to ${classification.intent}, but the wording is ambiguous. ${classification.reason}`
          : `I think this is closest to ${classification.intent}, but the wording is ambiguous.`,
      followUpSuggestions:
        classification.alternatives.length > 0
          ? classification.alternatives.map(intent => `Try the intent: ${intent}`)
          : getChatbotCapabilities().prompts.slice(0, 3)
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
    // System names in chat can be approximate. Resolve them against existing
    // nodes before executing any query that depends on a systemId.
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

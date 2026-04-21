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
// These intents depend on resolving a user-provided node name to a real
// systemId before the existing graph query can run.
const SYSTEM_ID_INTENTS = new Set([
  "getSystemById",
  "getDownstreamGraph",
  "listAffectedSystems",
  "listRootCauses"
]);

// Combine the fixed instruction block with the current user question so Gemini
// acts as a classifier, not as a free-form query generator.
function buildIntentPrompt(question) {
  return [TEXT_TO_CYPHER_SYSTEM_PROMPT, "", `User question: ${question}`].join("\n");
}

// Reuse the existing Gemini setup pattern from the explanation endpoint.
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

// Build a follow-up question that preserves the user intent but swaps in the
// canonical graph ID, so the frontend can rerun the query with one click.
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

// Combine exact, normalized, partial, and token overlap signals into one
// lightweight candidate score before asking Gemini to rerank.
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
    // Strongest lexical signal: user text already matches the stored ID except
    // for casing, so this candidate should dominate most fuzzy comparisons.
    score += 100;
    reasons.push("Exact case-insensitive match");
  }

  if (candidateNormalized === rawNormalized) {
    // Treat separators as formatting only so "payments svc", "PAYMENTS-SVC",
    // and "payments_svc" all land on the same compact representation.
    score += 90;
    reasons.push("Normalized name match");
  }

  if (candidateLower.includes(rawLower) || rawLower.includes(candidateLower)) {
    // Reward direct substring overlap when one side contains the other verbatim.
    score += 45;
    reasons.push("Direct text overlap");
  }

  if (
    rawNormalized &&
    candidateNormalized &&
    (candidateNormalized.includes(rawNormalized) || rawNormalized.includes(candidateNormalized))
  ) {
    // Allow partial matches after punctuation/spacing cleanup for cases like
    // "paymentssvc" versus "payments-svc-v2".
    score += 35;
    reasons.push("Normalized partial match");
  }

  if (rawTokens.length > 0) {
    const overlap = rawTokens.filter(token => candidateTokens.includes(token)).length;
    if (overlap > 0) {
      // Token overlap is a weaker signal than full-string match, but it helps
      // recover good candidates when the user only types fragments or words.
      score += Math.round((overlap / rawTokens.length) * 30);
      reasons.push(`Token overlap ${overlap}/${rawTokens.length}`);
    }
  }

  return { score, reasons };
}

// Gemini only reranks candidate IDs that were already found from the graph; it
// does not invent new nodes, which keeps resolution grounded in real data.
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

// Resolve a free-form node reference into either one canonical systemId or a
// short list of probable candidates that the user can choose from.
async function findSystemCandidates(question, intent, rawSystemId) {
  // Step 1: Ask Neo4j for a focused shortlist of likely IDs. This avoids
  // forcing users to type exact systemId formatting, and it reduces prompt size
  // for the later Gemini rerank step.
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
      const dbRankBoost =
        dbCandidates.length > 0 ? Math.max(0, 20 - index * 2) : 0;

      return {
        systemId,
        // Final pre-Gemini score combines lexical similarity with the Neo4j
        // shortlist order so the model only sees the strongest grounded matches.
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
  const scoreGap =
    topCandidate.score - (secondCandidate ? secondCandidate.score : 0);

  // Auto-resolve only when the best candidate is clearly ahead. Import rows are
  // allowed to create new nodes, so ambiguous existing matches should not be
  // guessed silently.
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

// Keep a deterministic local fallback so the chatbot still works for common
// phrasings even when Gemini is unavailable or returns unusable output.
function classifyQuestionHeuristically(question) {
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

  if (/\bwhat can you do\b|\bhelp\b|\bsupported queries\b|\bcapabilities\b/.test(normalized)) {
    return {
      status: "ok",
      intent: "listCapabilities",
      params,
      message: "Mapped to chatbot capability listing."
    };
  }

  if (/\bfull graph\b|\bentire graph\b|\ball nodes\b|\ball edges\b/.test(normalized)) {
    return { status: "ok", intent: "getFullGraph", params, message: "Mapped to full graph." };
  }

  if (/\blist systems\b|\bshow systems\b|\ball systems\b/.test(normalized)) {
    return { status: "ok", intent: "listSystems", params, message: "Mapped to system listing." };
  }

  if (/\bprotocol\b/.test(normalized)) {
    params.protocol = quotedValue || trailingValue(/protocol\s+([A-Za-z0-9_\- ]+)/i);
    return params.protocol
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
  }

  if (/\btype\b/.test(normalized)) {
    params.systemType = quotedValue || trailingValue(/type\s+([A-Za-z0-9_\- ]+)/i);
    return params.systemType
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
  }

  if (/\broot cause\b|\broot causes\b|\bupstream cause\b/.test(normalized)) {
    params.systemId = quotedValue;
    return params.systemId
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
  }

  if (/\baffected\b|\bimpact\b|\baffects\b|\bwhat will happen\b|\bis down\b/.test(normalized)) {
    params.systemId = quotedValue;
    return params.systemId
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
  }

  if (/\bdownstream\b/.test(normalized)) {
    params.systemId = quotedValue;
    return params.systemId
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
  }

  if (/\bsystem\b|\bdetails\b/.test(normalized)) {
    params.systemId = quotedValue;
    return params.systemId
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
  }

  return {
    status: "unsupported",
    intent: null,
    params,
    message: "This chatbot currently supports only the predefined graph queries."
  };
}

// Prefer Gemini for intent extraction, but fail closed into the local matcher
// so the endpoint stays bounded to supported graph queries.
async function classifyQuestion(question) {
  try {
    const ai = getAiClient();
    const response = await ai.models.generateContent({
      model: GEMINI_MODEL,
      contents: buildIntentPrompt(question)
    });

    return parseJsonResponse(response.text);
  } catch {
    return classifyQuestionHeuristically(question);
  }
}

function getChatbotCapabilities() {
  return {
    prompts: [
      "What systems are affected by AUTH-SVC?",
      "What are the root causes of PAYMENTS-SVC?",
      "Show the full graph.",
      "Show systems by type All-Star.",
      "Show edges by protocol Non-Rivals.",
      "Show system Shai Gilgeous-Alexander."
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
      "getFullGraph"
    ]
  };
}

// The chatbot only executes predefined service calls that already exist in the
// backend, which preserves the current manual graph management flow.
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
    default: {
      const error = new Error("Unsupported graph intent.");
      error.status = 400;
      throw error;
    }
  }
}

// Return both the matched intent metadata and the query result so callers can
// inspect how the question was routed.
export async function answerGraphQuery(question) {
  const classification = await classifyQuestion(question);

  if (classification.status !== "ok" || !classification.intent) {
    return classification;
  }

  // For node-specific intents, try to resolve the user phrase into a concrete
  // graph node first. If there is no confident single match, return candidates
  // for the frontend to render instead of executing the wrong query.
  if (SYSTEM_ID_INTENTS.has(classification.intent) && classification.params?.systemId) {
    const resolution = await findSystemCandidates(
      question,
      classification.intent,
      classification.params.systemId
    );

    if (resolution.resolvedSystemId) {
      classification.params.systemId = resolution.resolvedSystemId;
    } else if (resolution.candidates.length > 0) {
      return {
        ...classification,
        status: "needs_clarification",
        message: `I found probable node matches for \"${classification.params.systemId}\". Choose one to rerun the query.`,
        candidates: resolution.candidates.map(candidate => ({
          systemId: candidate.systemId,
          reasons: candidate.reasons,
          suggestedQuestion: candidate.suggestedQuestion
        }))
      };
    }
  }

  return {
    ...classification,
    data: await executeIntent(classification.intent, classification.params || {})
  };
}

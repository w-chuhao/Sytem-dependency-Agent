import { GoogleGenAI } from "@google/genai";
import {
  getDownstreamGraph,
  getFullGraph,
  getSystemById,
  listAffectedSystems,
  listEdgesByProtocol,
  listRootCauses,
  runReadOnlyCypher,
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

// Generated Cypher is a fallback for graph questions that miss the fixed intent
// router. Keep the default page small because model-generated reads may be less
// selective than the hand-written query constants.
const GENERATED_CYPHER_LIMIT = 25;

// Defense-in-depth for model-generated Cypher. The prompt already forbids these
// clauses, but validation treats Gemini output as untrusted input and rejects
// anything that could write data, invoke procedures, chain statements, or run
// administrative/planner operations.
const GENERATED_CYPHER_BANNED_KEYWORDS = [
  "CREATE",
  "MERGE",
  "SET",
  "REMOVE",
  "DELETE",
  "DETACH",
  "DROP",
  "CALL",
  "LOAD",
  "APOC",
  "FOREACH",
  "USE",
  "GRANT",
  "DENY",
  "REVOKE",
  "START",
  "STOP",
  "TERMINATE",
  "UNION",
  "PROFILE",
  "EXPLAIN"
];

// The fallback can only query the schema currently modeled by graphService.js
// and graphQueries.js. Unknown labels/relationship types are rejected so Gemini
// cannot drift into imaginary schema or unrelated database areas.
const GENERATED_CYPHER_ALLOWED_LABELS = new Set(["System"]);
const GENERATED_CYPHER_ALLOWED_RELATIONSHIPS = new Set(["AFFECTS"]);
const SYSTEM_CANDIDATE_POOL_LIMIT = Number.parseInt(
  process.env.SYSTEM_CANDIDATE_POOL_LIMIT || "40",
  10
);
const GRAPH_AGENT_MAX_STEPS = 3;
const GRAPH_AGENT_DEFAULT_FOLLOW_UPS = [
  "List systems.",
  "What systems are affected by AUTH-SVC?",
  "What are the root causes of PAYMENTS-SVC?"
];

// These are the only tools the read-only graph agent can invoke. They wrap
// existing graphService.js reads and the shared system reference resolver.
const GRAPH_AGENT_TOOL_SPECS = [
  {
    name: "resolveSystemReference",
    description: "Resolve an approximate system or node name to a stored systemId.",
    args: {
      rawSystemId: "string"
    }
  },
  {
    name: "getSystemById",
    description: "Get one stored system by exact resolved systemId.",
    args: {
      systemId: "string"
    }
  },
  {
    name: "listSystems",
    description: "List all stored systemIds.",
    args: {}
  },
  {
    name: "countSystems",
    description: "Count how many systems exist in the graph.",
    args: {}
  },
  {
    name: "listSystemTypes",
    description: "List distinct system types in the graph.",
    args: {}
  },
  {
    name: "getEdgesByProtocol",
    description: "List direct dependency edges for one protocol.",
    args: {
      protocol: "string"
    }
  },
  {
    name: "getSystemsByType",
    description: "List systems that match one system type.",
    args: {
      systemType: "string"
    }
  },
  {
    name: "getDownstreamGraph",
    description: "Get the direct downstream graph for one system.",
    args: {
      systemId: "string"
    }
  },
  {
    name: "listAffectedSystems",
    description: "List downstream systems affected if one system is down.",
    args: {
      systemId: "string"
    }
  },
  {
    name: "listRootCauses",
    description: "List upstream root-cause candidates for one system.",
    args: {
      systemId: "string"
    }
  },
  {
    name: "getFullGraph",
    description: "Return the full graph topology.",
    args: {}
  }
];

function getAiClient() {
  const apiKey = process.env.GEMINI_API_KEY?.trim();

  if (!apiKey) {
    const error = new Error("GEMINI_API_KEY is not configured.");
    error.status = 500;
    throw error;
  }

  return new GoogleGenAI({ apiKey });
}

function logGeminiCall(purpose) {
  console.log(`[Gemini] ${purpose} using ${GEMINI_MODEL}`);
}

function logGeminiDebug(label, value) {
  console.log(`[Gemini] ${label}:`, value);
}

function parseJsonResponse(text) {
  const trimmed = String(text || "").trim();
  const fenced = trimmed.match(/```json\s*([\s\S]*?)```/i);
  const candidate = fenced?.[1] || trimmed;
  return JSON.parse(candidate);
}

/**
 * Remove text that should not participate in keyword validation.
 *
 * This prevents false positives such as a system id containing "delete" while
 * still allowing the validator to scan the executable Cypher structure.
 *
 * @param {string} cypher
 * @returns {string}
 */
function stripCypherStringsAndComments(cypher) {
  return String(cypher || "")
    .replace(/\/\/.*$/gm, " ")
    .replace(/\/\*[\s\S]*?\*\//g, " ")
    .replace(/'(?:\\.|''|[^'])*'/g, "''")
    .replace(/"(?:\\.|""|[^"])*"/g, "\"\"");
}

/**
 * Trim Gemini output into one Cypher statement candidate.
 *
 * A trailing semicolon is tolerated because many examples include one, but any
 * remaining semicolon is rejected later as a possible multi-statement query.
 *
 * @param {string} cypher
 * @returns {string}
 */
function normalizeGeneratedCypher(cypher) {
  return String(cypher || "")
    .trim()
    .replace(/;+\s*$/g, "")
    .trim();
}

/**
 * Apply a backend row cap when Gemini omits LIMIT.
 *
 * @param {string} cypher
 * @returns {string}
 */
function ensureGeneratedCypherLimit(cypher) {
  if (/\bLIMIT\s+\d+\b/i.test(cypher)) {
    return cypher;
  }

  return `${cypher}\nLIMIT ${GENERATED_CYPHER_LIMIT}`;
}

/**
 * Validate Gemini-generated Cypher before Neo4j sees it.
 *
 * This validator intentionally accepts only a narrow read-only subset. It does
 * not try to parse every legal Cypher form; when in doubt, it rejects the query
 * and the caller falls back to the normal unsupported-answer path.
 *
 * @param {string | null | undefined} rawCypher
 * @returns {{ ok: true, cypher: string } | { ok: false, reason: string }}
 */
function validateGeneratedCypher(rawCypher) {
  const normalized = normalizeGeneratedCypher(rawCypher);

  if (!normalized) {
    return { ok: false, reason: "Gemini did not return a Cypher query." };
  }

  if (normalized.includes(";")) {
    return { ok: false, reason: "Generated Cypher must contain exactly one statement." };
  }

  const comparable = stripCypherStringsAndComments(normalized);

  if (!/^\s*(MATCH|OPTIONAL\s+MATCH|WITH|UNWIND)\b/i.test(comparable)) {
    return { ok: false, reason: "Generated Cypher must start with a read clause." };
  }

  if (!/\bRETURN\b/i.test(comparable)) {
    return { ok: false, reason: "Generated Cypher must include a RETURN clause." };
  }

  const bannedKeyword = GENERATED_CYPHER_BANNED_KEYWORDS.find(keyword =>
    new RegExp(`\\b${keyword}\\b`, "i").test(comparable)
  );

  if (bannedKeyword) {
    return {
      ok: false,
      reason: `Generated Cypher used forbidden keyword ${bannedKeyword}.`
    };
  }

  const schemaReferences = [...comparable.matchAll(/:([A-Za-z][A-Za-z0-9_]*)/g)].map(
    match => match[1]
  );

  for (const reference of schemaReferences) {
    if (
      !GENERATED_CYPHER_ALLOWED_LABELS.has(reference) &&
      !GENERATED_CYPHER_ALLOWED_RELATIONSHIPS.has(reference)
    ) {
      return {
        ok: false,
        reason: `Generated Cypher referenced unsupported schema token ${reference}.`
      };
    }
  }

  return {
    ok: true,
    cypher: ensureGeneratedCypherLimit(normalized)
  };
}

/**
 * Decide whether a fixed query returned too little data to satisfy the user.
 *
 * Empty fixed-query results are allowed to try the generated read-only fallback
 * because the user's wording may imply a relationship or aggregate that is not
 * covered by the current intent map.
 *
 * @param {unknown} data
 * @returns {boolean}
 */
function hasEmptyGraphResult(data) {
  if (data === null || data === undefined) {
    return true;
  }

  if (Array.isArray(data)) {
    return data.length === 0;
  }

  if (Array.isArray(data?.rows)) {
    return data.rows.length === 0;
  }

  if (Array.isArray(data?.systems)) {
    return data.systems.length === 0;
  }

  if (Array.isArray(data?.affected)) {
    return data.affected.length === 0;
  }

  if (Array.isArray(data?.rootCauses)) {
    return data.rootCauses.length === 0;
  }

  if (Array.isArray(data?.nodes) && Array.isArray(data?.edges)) {
    return data.nodes.length === 0 && data.edges.length === 0;
  }

  return false;
}

/**
 * Identify user requests that ask the chatbot to perform disabled writes.
 *
 * These requests should receive a conversational product answer, not the normal
 * hardcoded unsupported response and not the generated-Cypher fallback. The app
 * currently permits writes only through explicit UI flows such as Add System /
 * Edge and CSV import; destructive chat operations stay disabled.
 *
 * @param {string} question
 * @returns {{ operation: string, target: string, policy: string, alternatives: string[] } | null}
 */
function detectDisabledWriteRequest(question) {
  const normalized = String(question || "").toLowerCase();
  const asksForDelete = /\b(delete|remove|drop|detach|erase)\b/.test(normalized);
  const graphTarget = normalized.match(
    /\b(node|nodes|system|systems|edge|edges|relationship|relationships|dependency|dependencies)\b/
  )?.[1];

  if (!asksForDelete || !graphTarget) {
    return null;
  }

  return {
    operation: "delete",
    target: graphTarget,
    policy:
      "Delete operations are disabled in the chatbot. The chatbot may inspect the graph and explain supported workflows, but it cannot delete nodes, edges, relationships, dependencies, or systems.",
    alternatives: [
      "Use the graph query tools to inspect the node first.",
      "Use CSV import only for controlled dependency upserts.",
      "Ask which systems, edges, or dependencies reference the item before making manual database changes."
    ]
  };
}

/**
 * Detect graph-read language that deserves the generated read-only fallback.
 *
 * This is intentionally broad and semantic rather than an answer template. It
 * decides whether the question should be treated as a database read attempt
 * when the fixed intent classifier cannot map it to one supported intent.
 *
 * @param {string} question
 * @returns {boolean}
 */
function looksLikeGraphReadQuestion(question) {
  const normalized = String(question || "").toLowerCase();

  return /\b(node|nodes|system|systems|edge|edges|relationship|relationships|dependency|dependencies|graph|protocol|type|root cause|root causes|downstream|upstream|affected|impact|exists?|exist|called|named|profile)\b/.test(
    normalized
  );
}

function getMissingClassificationParams(classification) {
  const missing = [];

  if (SYSTEM_ID_INTENTS.has(classification?.intent) && !classification?.params?.systemId) {
    missing.push("systemId");
  }

  if (classification?.intent === "getEdgesByProtocol" && !classification?.params?.protocol) {
    missing.push("protocol");
  }

  if (classification?.intent === "getSystemsByType" && !classification?.params?.systemType) {
    missing.push("systemType");
  }

  return missing;
}

function sanitizeRecoveredParam(value) {
  const cleaned = String(value || "")
    .replace(/[?.!,]+$/g, "")
    .replace(/^(a|an|the)\s+/i, "")
    .trim();

  return cleaned.length >= 2 ? cleaned : "";
}

function mergeRecoveredParams(classification, recoveredParams) {
  return {
    ...classification,
    status: "ok",
    params: {
      systemId:
        classification?.params?.systemId ||
        sanitizeRecoveredParam(recoveredParams?.systemId) ||
        null,
      protocol:
        classification?.params?.protocol ||
        sanitizeRecoveredParam(recoveredParams?.protocol) ||
        null,
      systemType:
        classification?.params?.systemType ||
        sanitizeRecoveredParam(recoveredParams?.systemType) ||
        null
    },
    message: classification.message || "Recovered missing query parameters.",
    reason: `${classification.reason || ""} Recovered missing parameters from the user's wording.`
      .trim(),
    alternatives: classification.alternatives || []
  };
}

/**
 * Look up one allowed graph agent tool by name.
 *
 * The agent response is treated as untrusted model output, so every requested
 * tool name is checked against the fixed allowlist before execution.
 *
 * @param {string} toolName
 * @returns {{ name: string, description: string, args: Record<string, string> } | null}
 */
function getGraphAgentToolSpec(toolName) {
  return GRAPH_AGENT_TOOL_SPECS.find(tool => tool.name === toolName) || null;
}

/**
 * Compress a tool result into a prompt-friendly trace item.
 *
 * The agent only needs enough prior context to choose the next tool or answer
 * the user. Summarizing large arrays and graph payloads keeps the loop bounded
 * and avoids feeding full database responses back into every model step.
 *
 * @param {unknown} result
 * @returns {unknown}
 */
function summarizeToolResultForAgent(result) {
  if (result === null || result === undefined) {
    return null;
  }

  if (Array.isArray(result)) {
    return {
      kind: "array",
      count: result.length,
      sample: result.slice(0, 5)
    };
  }

  if (result?.status && Array.isArray(result?.candidates)) {
    return {
      status: result.status,
      resolvedSystemId: result.resolvedSystemId || null,
      candidates: result.candidates.slice(0, 5)
    };
  }

  if (typeof result === "object") {
    if (Array.isArray(result?.nodes) && Array.isArray(result?.edges)) {
      return {
        kind: "graph",
        nodeCount: result.nodes.length,
        edgeCount: result.edges.length,
        nodeSample: result.nodes.slice(0, 5),
        edgeSample: result.edges.slice(0, 5)
      };
    }

    if (Array.isArray(result?.rows)) {
      return {
        columns: result.columns || [],
        rowCount: result.rowCount || result.rows.length,
        sampleRows: result.rows.slice(0, 5)
      };
    }

    return result;
  }

  return result;
}

/**
 * Execute one approved read-only graph agent tool.
 *
 * This is the execution boundary for the new tool agent. It reuses existing
 * graphService.js reads and the shared system resolver rather than adding a new
 * database access path for agent calls.
 *
 * @param {string} toolName
 * @param {Record<string, unknown>} args
 * @param {string} question
 * @returns {Promise<unknown>}
 */
async function executeGraphAgentTool(toolName, args, question) {
  switch (toolName) {
    case "resolveSystemReference":
      return resolveSystemReference(question, String(args?.rawSystemId || "").trim());
    case "getSystemById":
      return getSystemById(String(args?.systemId || "").trim());
    case "listSystems":
      return listSystems();
    case "countSystems": {
      const systems = await listSystems();
      return {
        count: systems.length,
        label: "systems"
      };
    }
    case "listSystemTypes":
      return listSystemTypes();
    case "getEdgesByProtocol":
      return listEdgesByProtocol(String(args?.protocol || "").trim());
    case "getSystemsByType":
      return listSystemsByType(String(args?.systemType || "").trim());
    case "getDownstreamGraph":
      return getDownstreamGraph(String(args?.systemId || "").trim());
    case "listAffectedSystems":
      return listAffectedSystems(String(args?.systemId || "").trim());
    case "listRootCauses":
      return listRootCauses(String(args?.systemId || "").trim());
    case "getFullGraph":
      return getFullGraph();
    default: {
      const error = new Error(`Unsupported graph agent tool: ${toolName}`);
      error.status = 400;
      throw error;
    }
  }
}

/**
 * Normalize the agent's final answer into the frontend chat result shape.
 *
 * The frontend already expects `status`, `intent`, `message`, `answer`, `data`,
 * and `followUpSuggestions`. Keeping that shape stable lets the backend adopt a
 * tool agent without forcing a frontend response-contract rewrite.
 *
 * @param {any} finalAnswer
 * @param {unknown} lastToolData
 * @param {object[]} toolTrace
 * @returns {{ status: string, intent: string, message: string, answer: string, data: unknown, toolTrace: object[], followUpSuggestions: string[] }}
 */
function normalizeGraphAgentFinalAnswer(finalAnswer, lastToolData, toolTrace) {
  return {
    status: ["ok", "needs_clarification", "unsupported"].includes(finalAnswer?.status)
      ? finalAnswer.status
      : "ok",
    intent: "graphToolAgent",
    message: String(finalAnswer?.message || "Answered via read-only graph agent."),
    answer: String(finalAnswer?.answer || "").trim(),
    data: lastToolData,
    toolTrace,
    followUpSuggestions:
      Array.isArray(finalAnswer?.followUpSuggestions) && finalAnswer.followUpSuggestions.length > 0
        ? finalAnswer.followUpSuggestions.map(item => String(item).trim()).filter(Boolean).slice(0, 3)
        : GRAPH_AGENT_DEFAULT_FOLLOW_UPS
  };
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
    logGeminiCall("candidate reranking");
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
    logGeminiCall("intent classification");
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

/**
 * Run a bounded read-only graph agent loop.
 *
 * This is the primary chat path on this branch. Gemini can choose one of the
 * approved graph tools, inspect the returned data, and either ask for another
 * tool or produce a final grounded answer. The loop is deliberately short so
 * one user message cannot turn into an open-ended chain of model calls.
 *
 * @param {string} question
 * @param {ReturnType<typeof normalizeConversationHistory>} history
 * @returns {Promise<object | null>}
 */
async function runGraphToolAgent(question, history) {
  try {
    const ai = getAiClient();
    const toolTrace = [];
    let lastToolData = null;

    for (let step = 0; step < GRAPH_AGENT_MAX_STEPS; step += 1) {
      logGeminiCall(`graph tool agent step ${step + 1}`);
      const response = await ai.models.generateContent({
        model: GEMINI_MODEL,
        contents: graphChatPromptBuilder.buildToolAgentPrompt(question, history, {
          tools: GRAPH_AGENT_TOOL_SPECS,
          toolTrace,
          maxSteps: GRAPH_AGENT_MAX_STEPS - step
        })
      });
      const parsed = parseJsonResponse(response.text);
      logGeminiDebug("graph tool agent response", parsed);

      if (parsed?.type === "final_answer") {
        return normalizeGraphAgentFinalAnswer(parsed, lastToolData, toolTrace);
      }

      if (parsed?.type !== "tool_call") {
        return null;
      }

      const toolName = String(parsed?.tool || "").trim();
      const toolSpec = getGraphAgentToolSpec(toolName);

      if (!toolSpec) {
        return null;
      }

      const toolArgs = parsed?.args && typeof parsed.args === "object" ? parsed.args : {};
      const toolResult = await executeGraphAgentTool(toolName, toolArgs, question);
      lastToolData = toolResult;
      toolTrace.push({
        step: step + 1,
        tool: toolName,
        args: toolArgs,
        reason: String(parsed?.reason || "").trim(),
        result: summarizeToolResultForAgent(toolResult)
      });
    }

    return {
      status: "unsupported",
      intent: "graphToolAgent",
      message: "The graph agent reached its tool-call limit before finishing.",
      answer:
        "I could not finish the graph lookup within the allowed tool steps. Rephrase the question more specifically or ask for one smaller graph lookup.",
      data: lastToolData,
      toolTrace,
      followUpSuggestions: GRAPH_AGENT_DEFAULT_FOLLOW_UPS
    };
  } catch (error) {
    logGeminiDebug("graph tool agent failed", error?.message || error);
    return null;
  }
}

// Keep the natural-language answer grounded in the real query result. If Gemini
// is unavailable, fall back to a deterministic summary instead of failing the route.
async function synthesizeAnswer(question, classification, data, history) {
  try {
    const ai = getAiClient();
    logGeminiCall("answer synthesis");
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
    logGeminiCall("general chat fallback");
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

async function synthesizeProductFallbackAnswer(question, history, context) {
  try {
    const ai = getAiClient();
    logGeminiCall("product fallback");
    const response = await ai.models.generateContent({
      model: GEMINI_MODEL,
      contents: graphChatPromptBuilder.buildProductFallbackPrompt(question, history, context)
    });

    const answer = String(response.text || "").trim();
    if (answer) {
      return answer;
    }
  } catch {
    // Fall through to a deterministic answer so disabled operation requests do
    // not collapse back to the generic supported-query message.
  }

  return `${context.policy} You can still inspect the graph or use the existing controlled import and add-system workflows.`;
}

async function synthesizeSafeQueryFailureAnswer(question, history, failureReason) {
  return synthesizeProductFallbackAnswer(question, history, {
    reason: failureReason,
    policy:
      "The backend could not safely run a graph query for this wording. Answer naturally without claiming database results were found.",
    alternatives: [
      "Ask whether a specific system exists.",
      "Ask to show a system by its exact systemId.",
      "Ask to list systems, protocols, system types, or graph dependencies."
    ]
  });
}

async function buildDisabledWriteResponse(question, history, disabledRequest) {
  const context = {
    reason: `The user asked to ${disabledRequest.operation} a graph ${disabledRequest.target}.`,
    policy: disabledRequest.policy,
    alternatives: disabledRequest.alternatives
  };
  const answer = await synthesizeProductFallbackAnswer(question, history, context);

  return {
    status: "unsupported",
    intent: "blockedWriteOperation",
    params: {
      operation: disabledRequest.operation,
      target: disabledRequest.target
    },
    message: "This chatbot cannot perform destructive graph operations.",
    confidence: 0.95,
    reason: context.reason,
    alternatives: ["listSystems", "getSystemById", "explainImportCsv"],
    answer,
    followUpSuggestions: [
      "List systems.",
      "How do I import a CSV?",
      "What systems are affected by AUTH-SVC?"
    ]
  };
}

/**
 * Ask Gemini to recover required parameters that the main classifier missed.
 *
 * This keeps the flow AI-first without letting AI bypass the existing safety
 * model. The recovered value is only a raw reference phrase; system references
 * still pass through findSystemCandidates() before fixed queries execute.
 *
 * @param {string} question
 * @param {ReturnType<typeof normalizeConversationHistory>} history
 * @param {object} classification
 * @returns {Promise<object>}
 */
async function recoverMissingParamsWithGemini(question, history, classification) {
  const missing = getMissingClassificationParams(classification);

  if (missing.length === 0) {
    return classification;
  }

  try {
    const ai = getAiClient();
    logGeminiCall("missing parameter recovery");
    const response = await ai.models.generateContent({
      model: GEMINI_MODEL,
      contents: graphChatPromptBuilder.buildMissingParamsPrompt(question, history, {
        intent: classification.intent,
        missing
      })
    });
    const recovered = parseJsonResponse(response.text);
    const confidence = Number(recovered?.confidence);
    logGeminiDebug("missing parameter recovery response", recovered);

    if (!Number.isFinite(confidence) || confidence < 0.5) {
      logGeminiDebug("missing parameter recovery rejected", {
        reason: "confidence below threshold",
        confidence: recovered?.confidence
      });
      return classification;
    }

    const merged = mergeRecoveredParams(classification, recovered?.params || {});
    const stillMissing = getMissingClassificationParams(merged);
    logGeminiDebug("missing parameter recovery merged classification", {
      params: merged.params,
      stillMissing
    });

    if (stillMissing.length > 0) {
      logGeminiDebug("missing parameter recovery rejected", {
        reason: "required params still missing",
        stillMissing
      });
      return classification;
    }

    return {
      ...merged,
      confidence: Math.max(Number(classification.confidence) || 0, Math.min(confidence, 0.85)),
      reason: `${merged.reason} Recovery reason: ${String(recovered?.reason || "").trim()}`.trim()
    };
  } catch {
    return classification;
  }
}

/**
 * Try the controlled Gemini-generated Cypher path.
 *
 * The returned Cypher is validated, executed through a read transaction, and
 * then passed back into the normal answer synthesizer as grounded data. Any
 * prompt, parse, validation, or database failure is returned as structured
 * metadata so callers can choose a conversational safe-failure answer instead
 * of collapsing into the generic unsupported response.
 *
 * @param {string} question
 * @param {ReturnType<typeof normalizeConversationHistory>} history
 * @param {string} reason
 * @returns {Promise<{ ok: true, response: object } | { ok: false, reason: string }>}
 */
async function tryGeneratedCypherFallback(question, history, reason) {
  try {
    const ai = getAiClient();
    logGeminiCall("generated read-only Cypher fallback");
    const response = await ai.models.generateContent({
      model: GEMINI_MODEL,
      contents: graphChatPromptBuilder.buildGeneratedCypherPrompt(question, history)
    });
    const generated = parseJsonResponse(response.text);
    const validation = validateGeneratedCypher(generated?.cypher);

    if (!validation.ok) {
      return {
        ok: false,
        reason: validation.reason
      };
    }

    const data = await runReadOnlyCypher(validation.cypher);
    const classification = {
      status: "ok",
      intent: "generatedReadOnlyCypher",
      params: {
        cypher: validation.cypher,
        fallbackReason: reason,
        generationReason: String(generated?.reason || "").trim()
      },
      message: "Answered with a validated read-only Gemini-generated Cypher fallback.",
      confidence: 0.55,
      reason: generated?.reason || reason,
      alternatives: []
    };
    const answer = await synthesizeAnswer(question, classification, data, history);

    return {
      ok: true,
      response: {
        ...classification,
        data,
        answer,
        followUpSuggestions: getChatbotCapabilities().prompts.slice(0, 3)
      }
    };
  } catch (error) {
    return {
      ok: false,
      reason: error?.message || "Generated Cypher fallback failed."
    };
  }
}

// Return the matched routing metadata, the grounded query result, and a short
// natural-language answer so the frontend can behave more like a chat client.
export async function answerGraphQuery(question, history = []) {
  // Prefer the read-only tool agent first. It can decide which safe backend
  // tool to call without forcing the whole request through a brittle one-shot
  // classifier. If the agent fails or rate limits, fall back to the older
  // intent router below so the chat surface still degrades gracefully.
  const normalizedHistory = normalizeConversationHistory(history);
  const disabledWriteRequest = detectDisabledWriteRequest(question);

  if (disabledWriteRequest) {
    return buildDisabledWriteResponse(question, normalizedHistory, disabledWriteRequest);
  }

  const agentResult = await runGraphToolAgent(question, normalizedHistory);

  if (agentResult) {
    return agentResult;
  }

  let classification = await classifyQuestion(question, normalizedHistory);
  classification = await recoverMissingParamsWithGemini(
    question,
    normalizedHistory,
    classification
  );

  if (classification.status === "unsupported" || !classification.intent) {
    if (looksLikeGraphReadQuestion(question)) {
      // The fixed router remains the primary safety path. Unsupported graph-like
      // questions can still try generated Cypher, but only if validation approves it.
      const generatedFallback = await tryGeneratedCypherFallback(
        question,
        normalizedHistory,
        "The fixed intent router did not support this graph-like question."
      );

      if (generatedFallback.ok) {
        return generatedFallback.response;
      }

      const answer = await synthesizeSafeQueryFailureAnswer(
        question,
        normalizedHistory,
        generatedFallback.reason
      );

      return {
        ...classification,
        message: "No safe graph query could be generated for this wording.",
        reason: generatedFallback.reason,
        answer,
        followUpSuggestions: getChatbotCapabilities().prompts.slice(0, 3)
      };
    }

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

  if (hasEmptyGraphResult(data)) {
    // An empty fixed result can mean the fixed intent was too narrow for the
    // wording. Try a validated read-only query before giving the empty answer.
    const generatedFallback = await tryGeneratedCypherFallback(
      question,
      normalizedHistory,
      `The fixed ${resolvedClassification.intent} query returned no data.`
    );

    if (generatedFallback.ok) {
      return generatedFallback.response;
    }
  }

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

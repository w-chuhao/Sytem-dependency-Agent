import { GoogleGenAI } from "@google/genai";
import { explainGraphContext, GEMINI_MODEL } from "./aiService.js";
import {
  getDownstreamGraph,
  getFullGraph,
  getSystemById,
  listAffectedSystems,
  listEdgesByProtocol,
  listProtocols,
  listRootCauses,
  listSystemCandidates,
  listSystems,
  listSystemTypes,
  listSystemsByType
} from "./graphService.js";
import { graphChatPromptBuilder } from "./graphChat/GraphChatPromptBuilder.js";
import { normalizeConversationHistory } from "./graphChat/historyUtils.js";

const SYSTEM_CANDIDATE_POOL_LIMIT = Number.parseInt(
  process.env.SYSTEM_CANDIDATE_POOL_LIMIT || "40",
  10
);
const GRAPH_AGENT_MAX_STEPS = 5;
const GRAPH_AGENT_DEFAULT_FOLLOW_UPS = [
  "List systems.",
  "What systems are affected by AUTH-SVC?",
  "What are the root causes of PAYMENTS-SVC?"
];
const EXPLAINABLE_GRAPH_TOOLS = new Set([
  "getDownstreamGraph",
  "listAffectedSystems",
  "listRootCauses"
]);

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
    name: "listProtocols",
    description: "List distinct relationship protocols used by AFFECTS edges in the graph.",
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
    case "listProtocols":
      return listProtocols();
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
 * @returns {{ status: string, intent: string, message: string, answer: string, data: unknown, toolTrace: object[], followUpSuggestions: string[], aiExplanation?: string }}
 */
function normalizeGraphAgentFinalAnswer(finalAnswer, lastToolData, toolTrace, aiExplanation = "") {
  return {
    status: ["ok", "needs_clarification", "unsupported"].includes(finalAnswer?.status)
      ? finalAnswer.status
      : "ok",
    intent: "graphToolAgent",
    message: String(finalAnswer?.message || "Answered via read-only graph agent."),
    answer: String(finalAnswer?.answer || "").trim(),
    data: lastToolData,
    toolTrace,
    aiExplanation,
    followUpSuggestions:
      Array.isArray(finalAnswer?.followUpSuggestions) && finalAnswer.followUpSuggestions.length > 0
        ? finalAnswer.followUpSuggestions.map(item => String(item).trim()).filter(Boolean).slice(0, 3)
        : GRAPH_AGENT_DEFAULT_FOLLOW_UPS
  };
}

function shouldExplainGraphToolResult(toolTrace) {
  return toolTrace.some(item => EXPLAINABLE_GRAPH_TOOLS.has(item?.tool));
}

async function synthesizeGraphToolExplanation(question, history, toolTrace, graphData) {
  if (!shouldExplainGraphToolResult(toolTrace)) {
    return "";
  }

  try {
    return await explainGraphContext(buildGraphExplanationContextFromToolResult(toolTrace, graphData));
  } catch (error) {
    logGeminiDebug("chat graph explanation failed", error?.message || error);
    return "";
  }
}

function getLatestExplainableToolCall(toolTrace) {
  return [...toolTrace].reverse().find(item => EXPLAINABLE_GRAPH_TOOLS.has(item?.tool)) || null;
}

function buildGraphExplanationContextFromToolResult(toolTrace, graphData) {
  const toolCall = getLatestExplainableToolCall(toolTrace);
  const selected = String(toolCall?.args?.systemId || "").trim();

  if (toolCall?.tool === "listRootCauses") {
    return {
      queryMode: "root-cause-analysis",
      selected,
      inspected: null,
      affected: [],
      rootCauses: Array.isArray(graphData) ? graphData : [],
      protocolQuery: "",
      protocolEdges: [],
      systemTypeQuery: "",
      typedSystems: []
    };
  }

  if (toolCall?.tool === "getDownstreamGraph") {
    const nodes = Array.isArray(graphData?.nodes) ? graphData.nodes : [];
    const edges = Array.isArray(graphData?.edges) ? graphData.edges : [];

    return {
      queryMode: "impact-analysis",
      selected,
      inspected: null,
      affected: nodes.map(node => node.id).filter(id => id && id !== selected),
      rootCauses: [],
      protocolQuery: "",
      protocolEdges: edges.map(edge => ({
        fromSystem: edge.from,
        toSystem: edge.to,
        protocol: edge.protocol || "AFFECTS"
      })),
      systemTypeQuery: "",
      typedSystems: []
    };
  }

  return {
    queryMode: "impact-analysis",
    selected,
    inspected: null,
    affected: Array.isArray(graphData) ? graphData : [],
    rootCauses: [],
    protocolQuery: "",
    protocolEdges: [],
    systemTypeQuery: "",
    typedSystems: []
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
        const aiExplanation = await synthesizeGraphToolExplanation(
          question,
          history,
          toolTrace,
          lastToolData
        );
        return normalizeGraphAgentFinalAnswer(parsed, lastToolData, toolTrace, aiExplanation);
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

// Return the matched routing metadata, the grounded query result, and a short
// natural-language answer so the frontend can behave more like a chat client.
export async function answerGraphQuery(question, history = []) {
  // Prefer the read-only tool agent first. It can decide which safe backend
  // tool to call without forcing the whole request through a brittle one-shot
  // classifier. If the agent fails or rate limits, fall back only to a minimal
  // conversational response rather than a second full routing stack.
  const normalizedHistory = normalizeConversationHistory(history);
  const disabledWriteRequest = detectDisabledWriteRequest(question);

  if (disabledWriteRequest) {
    return buildDisabledWriteResponse(question, normalizedHistory, disabledWriteRequest);
  }

  const agentResult = await runGraphToolAgent(question, normalizedHistory);

  if (agentResult) {
    return agentResult;
  }
  return {
    status: "unsupported",
    intent: "graphToolAgentFallback",
    message: "The graph agent could not complete this request safely.",
    reason: "The primary read-only tool agent failed or returned invalid output.",
    answer: await synthesizeSafeQueryFailureAnswer(
      question,
      normalizedHistory,
      "The primary read-only graph agent could not produce a safe answer for this request."
    ),
    followUpSuggestions: GRAPH_AGENT_DEFAULT_FOLLOW_UPS
  };
}
